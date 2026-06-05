# control_function 统一启动文件 (control_function_launch.py)

## 文件说明

control_function无人机智能控制系统的统一启动文件，用于同时启动所有核心节点。通过一个launch文件即可部署完整的无人机控制系统�?

## 启动的节点列�?

| 节点�?| 包名 | 说明 |
|--------|------|------|
| `health_check` | control_function | 健康检查节�?|
| `sensor_sync` | control_function | 传感器融合节�?|
| `flight_control` | control_function | 飞行控制节点 |
| `gimbal_controller` | control_function | 云台控制节点 |
| `lights_control` | control_function | 灯光控制节点 |
| `semi_autonomous_patrol` | control_function | 半自动巡检节点 |

## 启动参数

| 参数 | 类型 | 默认�?| 说明 |
|------|------|--------|------|
| `use_sim_time` | bool | False | 是否使用仿真时间 |

## 启动命令

```bash
# 启动所有节�?
ros2 launch control_function control_function_launch.py

# 使用仿真时间
ros2 launch control_function control_function_launch.py use_sim_time:=true

# 查看节点列表
ros2 node list

# 查看所有话�?
ros2 topic list
```

## 节点启动顺序

启动顺序按照依赖关系排列�?

1. **health_check** - 最先启动，健康检查是所有操作的前置条件
2. **sensor_sync** - 传感器融合，为其他节点提供统一数据
3. **flight_control** - 飞行控制，依赖健康检查和传感器数�?
4. **gimbal_controller** - 云台控制，独立运�?
5. **lights_control** - 灯光控制，独立运�?
6. **semi_autonomous_patrol** - 半自动巡检，依赖飞行控�?

## 话题依赖关系�?

```
                    ┌─────────────────�?
                    �? health_check   �?
                    �?/control_function/    �?
                    �? can_takeoff    �?
                    └────────┬────────�?
                             �?
┌─────────────�?   ┌─────────────────�?   ┌─────────────────�?
�?livox_driver │───→│  sensor_sync    │───→│  flight_control �?
�?/livox/imu   �?   �?/control_function/    �?   �?/control_function/    �?
�?/livox/lidar �?   �? synced/*       �?   �? flight_state   �?
└─────────────�?   └─────────────────�?   └────────┬────────�?
                                                    �?
                    ┌─────────────────�?   ┌─────────────────�?
                    �?    oak相机     �?   �? semi_autonomous�?
                    �?/oak/rgb/*      �?   �?/control_function/    �?
                    �?/oak/depth/*    �?   �? patrol/*       �?
                    └────────┬────────�?   └────────┬────────�?
                             �?                     �?
                    ┌─────────────────�?   ┌─────────────────�?
                    │gimbal_controller�?   │gimbal_controller�?
                    �?/control_function/    │←───�? target_pose    �?
                    �?gimbal/*        �?   └─────────────────�?
                    └─────────────────�?
                             �?
                    ┌─────────────────�?
                    │lights_control  �?
                    �?/control_function/    �?
                    �?lights/*        �?
                    └─────────────────�?
```

## 快速验�?

启动后可通过以下命令验证各节点状态：

```bash
# 1. 检查节点运行状�?
ros2 node list
# 预期输出:
# /health_check
# /sensor_sync
# /flight_control
# /gimbal_controller
# /lights_control
# /semi_autonomous_patrol

# 2. 检查话题发�?
ros2 topic list | grep control_function
# 预期输出包含:
# /control_function/health_status
# /control_function/can_takeoff
# /control_function/synced/imu
# /control_function/synced/cloud
# /control_function/flight_state

# 3. 检查健康状�?
ros2 topic echo /control_function/health_status

# 4. 请求起飞
ros2 topic pub /control_function/mission_command std_msgs/String "data: takeoff"
```

## 单独启动某个节点

如需单独调试某个节点，可以：

```bash
# 仅启动健康检查节�?
ros2 run control_function health_check_node

# 仅启动飞行控制节�?
ros2 run control_function flight_control_node

# 仅启动云台控制节�?
ros2 run control_function gimbal_controller_node
```

## 参数配置

可通过YAML文件或launch参数覆盖默认配置�?

```yaml
# config/control_function.yaml
/**:
  ros__parameters:
    health_check:
      imu_stable_threshold: 0.5
      battery_min_voltage: 10.0
    flight_control:
      hover_altitude: 3.0
      rtl_altitude: 20.0
```

启动时加载：
```bash
ros2 launch control_function control_function_launch.py params_file:=config/control_function.yaml
```

## 注意事项

- 所有节点需要在ROS2环境下运�?
- 飞控相关话题需要mavros和px4驱动支持
- 相机话题需要OAK相机驱动支持
- 激光雷达话题需要Livox驱动支持

