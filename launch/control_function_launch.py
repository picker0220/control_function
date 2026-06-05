#!/usr/bin/env python3
"""
Unified launcher for the control_function package.
Prerequisite topic chain:
1. livox_ros_driver2 publishes /livox/imu and /livox/lidar
2. ego_frame_rectify/livox_input_rectify_node converts them to /livox/imu_rect and /livox/lidar_rect
3. FAST-LIO publishes /cloud_registered and /Odometry
4. ego_frame_rectify/rectify_frame_node converts /Odometry -> /ego_odom and /cloud_registered -> /ego_cloud
5. control_function nodes subscribe to the processed topics above
"""

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    nodes = [
        Node(
            package='ego_frame_rectify',
            executable='livox_input_rectify_node',
            name='livox_input_rectify_node',
            output='screen',
            parameters=[{
                'input_imu_topic': '/livox/imu',
                'output_imu_topic': '/livox/imu_rect',
                'input_lidar_topic': '/livox/lidar',
                'output_lidar_topic': '/livox/lidar_rect',
                'output_imu_frame': 'livox_imu_rect',
                'output_lidar_frame': 'livox_lidar_rect',
                'roll': 0.0,
                'pitch': -0.441,
                'yaw': 3.1415926,
            }]
        ),
        Node(
            package='ego_frame_rectify',
            executable='rectify_frame_node',
            name='rectify_frame_node',
            output='screen',
            parameters=[{
                'input_odom_topic': '/Odometry',
                'output_odom_topic': '/ego_odom',
                'input_cloud_topic': '/cloud_registered',
                'output_cloud_topic': '/ego_cloud',
                'input_frame': 'camera_init',
                'output_frame': 'planner_world',
                'tx': 0.0,
                'ty': 0.0,
                'tz': 0.0,
                'roll': 0.0,
                'pitch': 0.0,
                'yaw': 0.0,
            }]
        ),
        Node(
            package='control_function',
            executable='health_check_node',
            name='health_check',
            output='screen',
            parameters=[{'use_sim_time': False}]
        ),
        Node(
            package='control_function',
            executable='sensor_sync_node',
            name='sensor_sync',
            output='screen',
            parameters=[{'use_sim_time': False}]
        ),
        Node(
            package='control_function',
            executable='flight_control_node',
            name='flight_control',
            output='screen',
            parameters=[{'use_sim_time': False}]
        ),
        Node(
            package='control_function',
            executable='gimbal_controller_node',
            name='gimbal_controller',
            output='screen',
            parameters=[{'use_sim_time': False}]
        ),
        Node(
            package='control_function',
            executable='lights_control_node',
            name='lights_control',
            output='screen',
            parameters=[{'use_sim_time': False}]
        ),
        Node(
            package='control_function',
            executable='semi_autonomous_patrol_node',
            name='semi_autonomous_patrol',
            output='screen',
            parameters=[{'use_sim_time': False}]
        ),
    ]

    return LaunchDescription(nodes)
