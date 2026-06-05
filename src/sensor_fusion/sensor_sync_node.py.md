# 传感器融合与时间戳同步模�?(sensor_sync_node.py)

## 文件说明

传感器融合节点，负责**统一多传感器的时间戳**，确保IMU、RGB-D相机、云台相机、激光雷达等数据能够在同一时间基准下进行处理。通过message_filters实现硬件时间同步，同时具备传感器异常检测功能，保证数据质量�?

## 主要�?

### SensorSyncNode(Node)
传感器时间戳同步主节�?

#### 核心属�?
- `sync_tolerance` - 时间同步窗口（默�?0ms�?
- `last_imu_time/last_lidar_time/last_camera_time/last_depth_time` - 各传感器最后数据时�?
- `imu_timestamps/lidar_timestamps/camera_timestamps` - 时间戳记�?
- `camera_info` - 相机内参
- `current_gimbal_angle` - 当前云台角度

## 核心功能

### 1. 时间戳同�?
使用 message_filters 实现多传感器时间同步�?
- IMU (50ms窗口)
- 激光雷�?(50ms窗口)
- RGB相机 (50ms窗口)
- 深度相机 (50ms窗口)

### 2. 数据发布
同步后的数据通过以下话题发布�?
- `/control_function/synced/imu` - 同步IMU
- `/control_function/synced/cloud` - 同步点云
- `/control_function/synced/rgb` - 同步RGB图像
- `/control_function/synced/depth` - 同步深度图像

### 3. 传感器异常检�?

#### IMU异常检�?
- 检测角速度突变�?10.0 rad/s视为异常�?
- 检测时间戳跳变�?1ms可能是噪声）

#### 激光雷达异常检�?
- 检测点云密度（<100点视为异常）
- 检测距离范�?

### 4. 健康状态监�?
�?秒检查各传感器状态，发布�?`/control_function/sensor_health`:
- `IMU_OK|IMU_DELAY`
- `LIDAR_OK|LIDAR_DELAY`
- `CAMERA_OK|CAMERA_DELAY`

## 订阅的话�?

| 话题�?| 类型 | 说明 |
|--------|------|------|
| `/livox/imu_rect` | Imu | 校正后的IMU数据 |
| `/livox/lidar_rect` | PointCloud2 | 校正后的激光雷达点�?|
| `/oak/rgb/image_raw` | Image | RGB相机原始图像 |
| `/oak/depth/image_raw` | Image | 深度相机图像 |
| `/oak/rgb/camera_info` | CameraInfo | RGB相机内参 |
| `/mavros/mount_control/orientation` | PoseStamped | 云台角度 |

## 发布的话�?

| 话题�?| 类型 | 说明 |
|--------|------|------|
| `/control_function/synced/imu` | Imu | 时间同步后的IMU |
| `/control_function/synced/cloud` | PointCloud2 | 时间同步后的点云 |
| `/control_function/synced/rgb` | Image | 时间同步后的RGB�?|
| `/control_function/synced/depth` | Image | 时间同步后的深度�?|
| `/control_function/sensor_health` | String | 传感器健康状�?|

## 数据结构

### 时间戳同步原�?
```
原始数据 (不同时间�?:
  IMU:    t1
  Lidar:  t2
  Camera: t3

同步�?(统一时间�?:
  找到 t1, t2, t3 �?50ms 窗口内的数据
  将它们标记为同一时刻的数�?
```

### get_timestamp()
从ros2时间戳转换为秒（float�?

### get_synced_sensor_data() -> SensorData
返回当前时刻融合后的SensorData对象

## 异常阈�?

```python
IMU角速度突变阈�? 10.0 rad/s
点云最小点�? 100
IMU最大间�? 0.1�?
Lidar最大间�? 0.2�?
Camera最大间�? 0.1�?
```

## 使用示例

```bash
# 监听同步后的传感器数�?
ros2 topic echo /control_function/synced/imu
ros2 topic echo /control_function/synced/cloud
ros2 topic echo /control_function/synced/rgb

# 监听传感器健康状�?
ros2 topic echo /control_function/sensor_health
```

## 注意事项

- 需要所有传感器话题有稳定输出才能有效同�?
- 如果某个传感器长时间无数据，会标记为DELAY
- 同步窗口50ms适用于大多数机器人应用场�?
- 可根据实际需求调整sync_tolerance�

