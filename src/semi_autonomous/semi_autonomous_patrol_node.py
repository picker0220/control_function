#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Path
from visualization_msgs.msg import Marker, MarkerArray
from std_msgs.msg import Bool, String


class InspectionTarget:
    def __init__(self, id: int, position: tuple, priority: int = 0, inspection_type: str = 'default'):
        self.id = id
        self.position = position
        self.priority = priority
        self.inspection_type = inspection_type
        self.visited = False
        self.inspected_count = 0


class SemiAutonomousPatrolNode(Node):
    def __init__(self):
        super().__init__('semi_autonomous_patrol_node')
        self.inspection_targets = []
        self.current_target_index = 0
        self.target_height = 5.0
        self.observation_distance = 3.0
        self.yaw_offset = 0.0
        self.min_target_distance = 2.0
        self.is_patrol_active = False
        self.is_paused = False
        self.auto_control_gimbal = True

        self.waypoints_pub = self.create_publisher(Path, '/control_function/patrol/waypoints', 10)
        self.target_marker_pub = self.create_publisher(MarkerArray, '/control_function/patrol/targets_marker', 10)
        self.gimbal_target_pub = self.create_publisher(PoseStamped, '/control_function/gimbal/target_pose', 10)
        self.mission_cmd_pub = self.create_publisher(String, '/control_function/mission_command', 10)
        self.status_pub = self.create_publisher(String, '/control_function/patrol/status', 10)

        qos_reliable = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=10)
        self.create_subscription(PoseStamped, '/control_function/patrol/add_target', self.add_target_callback, qos_reliable)
        self.create_subscription(Marker, '/control_function/patrol/region_select', self.region_select_callback, qos_reliable)
        self.create_subscription(String, '/control_function/patrol/command', self.patrol_command_callback, qos_reliable)
        self.create_subscription(Bool, '/control_function/patrol/gimbal_auto', self.gimbal_auto_callback, qos_reliable)
        self.create_subscription(PoseStamped, '/Odometry', self.odom_callback, qos_reliable)

        self.create_timer(0.5, self.patrol_loop)
        self.create_timer(1.0, self.publish_markers)
        self.get_logger().info('SemiAutonomousPatrolNode started')

    def add_target_callback(self, msg: PoseStamped):
        pos = msg.pose.position
        target = InspectionTarget(len(self.inspection_targets), (pos.x, pos.y, pos.z), 50, 'point')
        self.inspection_targets.append(target)
        self.get_logger().info(f'Added target ({pos.x:.1f}, {pos.y:.1f}, {pos.z:.1f})')

    def region_select_callback(self, msg: Marker):
        if msg.type == Marker.CUBE or msg.type == Marker.SPHERE:
            center = msg.pose.position
            scale = msg.scale
            grid_size = 3
            for i in range(grid_size):
                for j in range(grid_size):
                    x = center.x - scale.x / 2 + (i + 0.5) * scale.x / grid_size
                    y = center.y - scale.y / 2 + (j + 0.5) * scale.y / grid_size
                    target = InspectionTarget(len(self.inspection_targets), (x, y, self.target_height), 30, 'region')
                    self.inspection_targets.append(target)
            self.get_logger().info(f'Region converted to {grid_size * grid_size} patrol targets')

    def patrol_command_callback(self, msg: String):
        command = msg.data.lower()
        if command == 'start':
            self.start_patrol()
        elif command == 'stop':
            self.stop_patrol()
        elif command == 'pause':
            self.pause_patrol()
        elif command == 'resume':
            self.resume_patrol()
        elif command == 'skip':
            self.skip_current_target()
        elif command == 'clear':
            self.clear_targets()

    def gimbal_auto_callback(self, msg: Bool):
        self.auto_control_gimbal = msg.data

    def odom_callback(self, msg: PoseStamped):
        self.current_position = msg.pose.position

    def start_patrol(self):
        if len(self.inspection_targets) == 0:
            self.get_logger().warn('No patrol targets available')
            return
        self.is_patrol_active = True
        self.is_paused = False
        self.current_target_index = 0
        waypoints = self.generate_waypoints()
        self.publish_waypoints(waypoints)
        cmd = String(); cmd.data = 'start'; self.mission_cmd_pub.publish(cmd)
        self.get_logger().info(f'Patrol started with {len(waypoints)} waypoints')

    def stop_patrol(self):
        self.is_patrol_active = False
        self.is_paused = False
        self.get_logger().info('Patrol stopped')

    def pause_patrol(self):
        self.is_paused = True
        cmd = String(); cmd.data = 'pause'; self.mission_cmd_pub.publish(cmd)
        self.get_logger().info('Patrol paused')

    def resume_patrol(self):
        self.is_paused = False
        cmd = String(); cmd.data = 'resume'; self.mission_cmd_pub.publish(cmd)
        self.get_logger().info('Patrol resumed')

    def skip_current_target(self):
        if self.current_target_index < len(self.inspection_targets):
            self.inspection_targets[self.current_target_index].visited = True
            self.current_target_index += 1
            self.get_logger().info(f'Skipped target {self.current_target_index}')

    def clear_targets(self):
        self.inspection_targets = []
        self.current_target_index = 0
        self.get_logger().info('Cleared all patrol targets')

    def generate_waypoints(self) -> list:
        return [(x, y, z, self.yaw_offset) for (x, y, z) in [t.position for t in self.inspection_targets]]

    def publish_waypoints(self, waypoints: list):
        path = Path()
        path.header.stamp = self.get_clock().now().to_msg()
        path.header.frame_id = 'map'
        for wp in waypoints:
            pose = PoseStamped()
            pose.header.stamp = path.header.stamp
            pose.header.frame_id = 'map'
            pose.pose.position.x = wp[0]
            pose.pose.position.y = wp[1]
            pose.pose.position.z = wp[2]
            path.poses.append(pose)
        self.waypoints_pub.publish(path)

    def patrol_loop(self):
        if not self.is_patrol_active or self.is_paused:
            return
        if self.current_target_index >= len(self.inspection_targets):
            self.get_logger().info('All patrol targets completed')
            self.is_patrol_active = False
            return
        if self.auto_control_gimbal:
            self.control_gimbal_for_target()
        self.publish_status()

    def control_gimbal_for_target(self):
        if self.current_target_index >= len(self.inspection_targets):
            return
        target = self.inspection_targets[self.current_target_index]
        gimbal_pose = PoseStamped()
        gimbal_pose.header.stamp = self.get_clock().now().to_msg()
        gimbal_pose.header.frame_id = 'map'
        gimbal_pose.pose.position.x = target.position[0]
        gimbal_pose.pose.position.y = target.position[1]
        gimbal_pose.pose.position.z = target.position[2]
        self.gimbal_target_pub.publish(gimbal_pose)

    def publish_markers(self):
        marker_array = MarkerArray()
        for i, target in enumerate(self.inspection_targets):
            marker = Marker()
            marker.header.stamp = self.get_clock().now().to_msg()
            marker.header.frame_id = 'map'
            marker.id = i
            marker.type = Marker.SPHERE
            marker.action = Marker.ADD
            marker.pose.position.x = target.position[0]
            marker.pose.position.y = target.position[1]
            marker.pose.position.z = target.position[2]
            marker.scale.x = marker.scale.y = marker.scale.z = 0.5
            if target.visited:
                marker.color.r, marker.color.g, marker.color.b = 0.0, 1.0, 0.0
            elif i == self.current_target_index:
                marker.color.r, marker.color.g, marker.color.b = 1.0, 1.0, 0.0
            else:
                marker.color.r, marker.color.g, marker.color.b = 1.0, 0.5, 0.0
            marker.color.a = 1.0
            marker_array.markers.append(marker)
        self.target_marker_pub.publish(marker_array)

    def publish_status(self):
        status = String()
        total = len(self.inspection_targets)
        current = self.current_target_index
        visited = len([t for t in self.inspection_targets if t.visited])
        status.data = f'patrol|{current}|{total}|{visited}'
        self.status_pub.publish(status)


def main(args=None):
    rclpy.init(args=args)
    node = SemiAutonomousPatrolNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
