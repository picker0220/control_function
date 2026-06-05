#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import Image, Imu, CameraInfo, PointCloud2
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import String
from common.core_types import SensorData


class SensorSyncNode(Node):
    def __init__(self):
        super().__init__('sensor_sync_node')

        self.last_imu_time = None
        self.last_lidar_time = None
        self.last_camera_time = None
        self.last_depth_time = None

        self.imu_timestamps = []
        self.lidar_timestamps = []
        self.camera_timestamps = []

        self.synced_imu_pub = self.create_publisher(Imu, '/control_function/synced/imu', 10)
        self.synced_cloud_pub = self.create_publisher(PointCloud2, '/control_function/synced/cloud', 10)
        self.synced_depth_pub = self.create_publisher(Image, '/control_function/synced/depth', 10)
        self.synced_rgb_pub = self.create_publisher(Image, '/control_function/synced/rgb', 10)
        self.sensor_health_pub = self.create_publisher(String, '/control_function/sensor_health', 10)

        self.camera_info = None
        self.current_gimbal_angle = (0.0, 0.0, 0.0)

        qos_reliable = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=10)
        qos_sensor = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST, depth=10)

        self.create_subscription(Imu, '/livox/imu_rect', self.imu_callback, qos_sensor)
        self.create_subscription(PointCloud2, '/cloud_registered', self.lidar_callback, qos_sensor)
        self.create_subscription(Image, '/oak/rgb/image_raw', self.rgb_callback, qos_reliable)
        self.create_subscription(Image, '/oak/depth/image_raw', self.depth_callback, qos_reliable)
        self.create_subscription(CameraInfo, '/oak/rgb/camera_info', self.camera_info_callback, qos_reliable)
        self.create_subscription(PoseStamped, '/mavros/mount_control/orientation', self.gimbal_callback, qos_reliable)

        self.create_timer(1.0, self.check_sensor_health)
        self.get_logger().info('SensorSyncNode started')

    def imu_callback(self, msg: Imu):
        self.last_imu_time = self.get_timestamp(msg.header.stamp)
        self.imu_timestamps.append(self.last_imu_time)
        self.detect_imu_anomaly(msg)
        self.synced_imu_pub.publish(msg)

    def lidar_callback(self, msg: PointCloud2):
        self.last_lidar_time = self.get_timestamp(msg.header.stamp)
        self.lidar_timestamps.append(self.last_lidar_time)
        self.detect_lidar_anomaly(msg)
        self.synced_cloud_pub.publish(msg)

    def rgb_callback(self, msg: Image):
        self.last_camera_time = self.get_timestamp(msg.header.stamp)
        self.camera_timestamps.append(self.last_camera_time)
        self.synced_rgb_pub.publish(msg)

    def depth_callback(self, msg: Image):
        self.last_depth_time = self.get_timestamp(msg.header.stamp)
        self.synced_depth_pub.publish(msg)

    def camera_info_callback(self, msg: CameraInfo):
        self.camera_info = msg

    def gimbal_callback(self, msg: PoseStamped):
        self.current_gimbal_angle = (0.0, 0.0, 0.0)

    def get_timestamp(self, stamp) -> float:
        return stamp.sec + stamp.nanosec / 1e9

    def detect_imu_anomaly(self, msg: Imu):
        if hasattr(self, 'last_imu'):
            dx = abs(msg.angular_velocity.x - self.last_imu.angular_velocity.x)
            dy = abs(msg.angular_velocity.y - self.last_imu.angular_velocity.y)
            dz = abs(msg.angular_velocity.z - self.last_imu.angular_velocity.z)
            if dx > 10.0 or dy > 10.0 or dz > 10.0:
                self.get_logger().warn('IMU angular velocity spike detected')
        self.last_imu = msg

    def detect_lidar_anomaly(self, msg: PointCloud2):
        point_count = msg.width * msg.height
        if point_count < 100:
            self.get_logger().warn(f'Point cloud too sparse: {point_count}')

    def check_sensor_health(self):
        now = self.get_clock().now().nanoseconds / 1e9
        health_msg = String()
        health_msg.data = ''
        health_msg.data += 'IMU_DELAY|' if self.last_imu_time and (now - self.last_imu_time) > 0.1 else 'IMU_OK|'
        health_msg.data += 'LIDAR_DELAY|' if self.last_lidar_time and (now - self.last_lidar_time) > 0.2 else 'LIDAR_OK|'
        health_msg.data += 'CAMERA_DELAY|' if self.last_camera_time and (now - self.last_camera_time) > 0.1 else 'CAMERA_OK|'
        self.sensor_health_pub.publish(health_msg)

    def get_synced_sensor_data(self) -> SensorData:
        return SensorData(
            timestamp=self.get_clock().now().nanoseconds / 1e9,
            imu_ok=self.last_imu_time is not None,
            lidar_ok=self.last_lidar_time is not None,
            camera_ok=self.last_camera_time is not None,
            rgb_depth_ok=self.last_depth_time is not None,
            gimbal_angle=self.current_gimbal_angle,
        )


def main(args=None):
    rclpy.init(args=args)
    node = SensorSyncNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
