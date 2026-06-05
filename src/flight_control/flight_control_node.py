#!/usr/bin/env python3
import math
from typing import Optional

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from std_msgs.msg import Bool, String
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry
from mavros_msgs.msg import State, ExtendedState, HomePosition
from px4_msgs.msg import VehicleStatus, VehicleCommand, TrajectorySetpoint

from common.core_types import FlightState, ControlSource, FlightMission
from health_check.health_check_node import HealthCheckNode


class FlightControlNode(Node):
    def __init__(self):
        super().__init__('flight_control_node')
        self.flight_state = FlightState.DISARMED
        self.control_source = ControlSource.RC
        self.last_control_time = self.get_clock().now()
        self.last_rc_command_time = None
        self.current_mission: Optional[FlightMission] = None
        self.current_waypoint_index = 0
        self.home_position = None

        self.HOVER_ALTITUDE = 3.0
        self.RTL_ALTITUDE = 20.0
        self.LOST_SIGNAL_TIMEOUT = 5.0
        self.LOW_BATTERY_THRESHOLD = 20.0

        self.vehicle_command_pub = self.create_publisher(VehicleCommand, '/px4_msgs/vehicle_command', 10)
        self.setpoint_pub = self.create_publisher(TrajectorySetpoint, '/px4_msgs/trajectory_setpoint', 10)
        self.state_pub = self.create_publisher(String, '/control_function/flight_state', 10)

        qos_reliable = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=10)
        self.create_subscription(State, '/mavros/state', self.state_callback, qos_reliable)
        self.create_subscription(ExtendedState, '/mavros/extended_state', self.extended_state_callback, qos_reliable)
        self.create_subscription(HomePosition, '/mavros/home_position/home', self.home_position_callback, qos_reliable)
        self.create_subscription(VehicleStatus, '/px4_msgs/vehicle_status', self.vehicle_status_callback, qos_reliable)
        self.create_subscription(Odometry, '/mavros/local_position/odom', self.odom_callback, qos_reliable)
        self.create_subscription(Bool, '/control_function/safety_override', self.safety_override_callback, qos_reliable)
        self.create_subscription(String, '/control_function/mission_command', self.mission_command_callback, qos_reliable)

        self.create_timer(0.1, self.control_loop)
        self.create_timer(1.0, self.state_publish_loop)
        self.get_logger().info('FlightControlNode started')

    def state_callback(self, msg: State):
        self.mavros_state = msg

    def extended_state_callback(self, msg: ExtendedState):
        self.extended_state = msg

    def home_position_callback(self, msg: HomePosition):
        self.home_position = msg

    def vehicle_status_callback(self, msg: VehicleStatus):
        self.vehicle_status = msg

    def odom_callback(self, msg: Odometry):
        self.current_odom = msg

    def safety_override_callback(self, msg: Bool):
        if msg.data:
            self.trigger_emergency_stop()

    def mission_command_callback(self, msg: String):
        command = msg.data.lower()
        if command == 'takeoff':
            self.request_takeoff()
        elif command == 'land':
            self.request_land()
        elif command == 'rtl':
            self.request_return_home()
        elif command == 'hover':
            self.request_hover()
        elif command == 'pause':
            self.pause_mission()
        elif command == 'resume':
            self.resume_mission()

    def request_takeoff(self, target_altitude: float = None):
        health_node = HealthCheckNode()
        report = health_node.preflight_checks()
        if report.status.value >= 2:
            self.get_logger().error(f'Takeoff blocked by preflight check: {report.errors}')
            return False
        if target_altitude is None:
            target_altitude = self.HOVER_ALTITUDE
        self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_NAV_TAKEOFF, target_altitude)
        self.flight_state = FlightState.TAKEOFF
        self.get_logger().info(f'Takeoff requested to altitude {target_altitude} m')
        return True

    def publish_vehicle_command(self, command: int, param1: float = 0, param2: float = 0, param7: float = 0):
        cmd = VehicleCommand()
        cmd.timestamp = self.get_clock().now().nanoseconds // 1000
        cmd.command = command
        cmd.param1 = param1
        cmd.param2 = param2
        cmd.param7 = param7
        self.vehicle_command_pub.publish(cmd)

    def request_land(self):
        self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_NAV_LAND)
        self.flight_state = FlightState.LANDING
        self.get_logger().info('Land requested')

    def request_hover(self):
        if not hasattr(self, 'current_odom'):
            self.get_logger().warn('Current odometry unavailable')
            return
        hover_pose = self.current_odom.pose.pose
        self.publish_position_setpoint(hover_pose.position.x, hover_pose.position.y, hover_pose.position.z, 0.0)
        self.flight_state = FlightState.HOVER
        self.get_logger().info('Hover requested')

    def publish_position_setpoint(self, x: float, y: float, z: float, yaw: float = 0.0):
        setpoint = TrajectorySetpoint()
        setpoint.timestamp = self.get_clock().now().nanoseconds // 1000
        setpoint.position = [x, y, z]
        setpoint.yaw = yaw
        self.setpoint_pub.publish(setpoint)

    def load_mission(self, waypoints: list):
        self.current_mission = FlightMission(waypoints=waypoints, return_home_altitude=self.RTL_ALTITUDE)
        self.current_waypoint_index = 0
        self.flight_state = FlightState.MISSION
        self.get_logger().info(f'Mission loaded with {len(waypoints)} waypoints')

    def execute_mission(self):
        if self.current_mission is None:
            return
        if self.current_waypoint_index >= len(self.current_mission.waypoints):
            self.request_return_home()
            return
        x, y, z, yaw = self.current_mission.waypoints[self.current_waypoint_index]
        self.publish_position_setpoint(x, y, z, yaw)
        if hasattr(self, 'current_odom'):
            dist = math.sqrt(
                (self.current_odom.pose.pose.position.x - x) ** 2 +
                (self.current_odom.pose.pose.position.y - y) ** 2 +
                (self.current_odom.pose.pose.position.z - z) ** 2
            )
            if dist < 1.0:
                self.current_waypoint_index += 1

    def pause_mission(self):
        self.flight_state = FlightState.HOVER
        self.get_logger().info('Mission paused')

    def resume_mission(self):
        if self.flight_state == FlightState.HOVER:
            self.flight_state = FlightState.MISSION
            self.get_logger().info('Mission resumed')

    def check_lost_signal(self):
        if self.last_control_time is None:
            return False
        elapsed = (self.get_clock().now() - self.last_control_time).nanoseconds / 1e9
        return elapsed > self.LOST_SIGNAL_TIMEOUT

    def request_return_home(self):
        if self.home_position is None and hasattr(self, 'current_odom'):
            self.home_position = self.current_odom.pose.pose.position
        self.flight_state = FlightState.RETURN_HOME
        self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_NAV_RETURN_TO_LAUNCH)
        self.get_logger().info('Return-home requested')

    def check_low_battery(self) -> bool:
        if hasattr(self, 'vehicle_status') and hasattr(self.vehicle_status, 'battery_remaining'):
            return self.vehicle_status.battery_remaining < self.LOW_BATTERY_THRESHOLD
        return False

    def trigger_emergency_stop(self):
        self.flight_state = FlightState.EMERGENCY
        self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM, 0.0)
        self.get_logger().warn('Emergency stop triggered')

    def control_loop(self):
        now = self.get_clock().now()
        if self.check_lost_signal() and self.flight_state not in [FlightState.RETURN_HOME, FlightState.LANDING, FlightState.EMERGENCY]:
            self.get_logger().warn('Signal timeout, triggering return-home')
            self.request_return_home()
        if self.check_low_battery() and self.flight_state not in [FlightState.RETURN_HOME, FlightState.LANDING]:
            self.get_logger().warn('Low battery, triggering return-home')
            self.request_return_home()
        if self.flight_state == FlightState.MISSION:
            self.execute_mission()
        self.last_control_time = now

    def state_publish_loop(self):
        state_msg = String()
        state_msg.data = f'{self.flight_state.name}|{self.control_source.name}'
        self.state_pub.publish(state_msg)


def main(args=None):
    rclpy.init(args=args)
    node = FlightControlNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
