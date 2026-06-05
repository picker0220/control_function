# 健康检查模�?(health_check_node.py)

## 文件说明

无人机健康检查节点，负责**起飞前自动检�?*�?*飞行中持续监�?*。通过订阅传感器数据，实现对电机、电调、IMU、通信、存储等关键系统的健康状态评估，并在异常时触发相应的保护措施�?

## 主要�?

### HealthCheckNode(Node)
健康检查主节点

#### 构造函数参�?
�?

#### 核心属�?
- `imu_buffer` - IMU数据缓冲（最�?00条）
- `battery_buffer` - 电池数据缓冲（最�?0条）
- `gps_buffer` - GPS数据缓冲（最�?0条）
- `health_report` - 当前健康报告
- `is_flying` - 是否处于飞行状�?

#### 关键阈值配�?
```python
IMU_STABLE_THRESHOLD = 0.5     # rad/s, 角速度标准差阈�?
BATTERY_MIN_VOLTAGE = 10.0     # V, 电池最低电�?
BATTERY_MIN_LEVEL = 20.0       # %, 电池最低电�?
GPS_MIN_SATELLITES = 6        # 最小卫星数
LIDAR_MIN_RANGE = 0.3         # m, 激光雷达最小测�?
LIDAR_MAX_RANGE = 100.0       # m, 激光雷达最大测�?
```

## 核心方法

### preflight_checks() -> HealthReport
**起飞前检�?*，在每次起飞前调用，检查以下项目：
1. **电机检�?* - 验证电机解锁状�?
2. **电调检�?* - 验证电调响应
3. **IMU检�?* - 通过统计分析判断IMU数据稳定�?
4. **GPS检�?* - 验证GPS信号漂移
5. **通信链路检�?* - 通过heartbeat检测连�?
6. **存储检�?* - 验证日志存储能力

**返回**: HealthReport对象，包含status、errors、warnings

### in_flight_monitor() -> DegradationStrategy
**飞行中监�?*，在飞行过程中持续调用：
1. **风扰检�?* - 通过IMU角速度方差判断�?2.0 rad/s为强风扰�?
2. **姿态漂移检�?* - 检测roll/pitch是否超过45�?
3. **定位质量检�?* - 通过里程计协方差判断
4. **电池检�?* - 检测电量是否低于阈�?

**返回**: DegradationStrategy降级策略对象

### periodic_check()
**定时健康检�?*，每0.5秒执行一次：
- 飞行中调�?`in_flight_monitor()`
- 非飞行状态调�?`preflight_checks()`

## 订阅的话�?

| 话题�?| 类型 | 说明 |
|--------|------|------|
| `/livox/imu_rect` | Imu | 校正后的IMU数据 |
| `/mavros/imu/data_raw` | Imu | 飞控原始IMU数据 |
| `/mavros/battery/status` | BatteryState | 电池状�?|
| `/mavros/global_position/global` | NavSatFix | GPS定位 |
| `/px4_msgs/vehicle_status` | VehicleStatus | PX4飞控状�?|
| `/Odometry` | PoseStamped | 里程计（定位质量�?|

## 发布的话�?

| 话题�?| 类型 | 说明 |
|--------|------|------|
| `/control_function/health_status` | String | 健康状态字符串 |
| `/control_function/fault_report` | String | 故障报告（降级策略） |
| `/control_function/can_takeoff` | Bool | 是否允许起飞 |

## 使用示例

```bash
# 手动触发健康检�?
ros2 topic pub /control_function/health_check_trigger std_msgs/Empty "{}"

# 监听健康状�?
ros2 topic echo /control_function/health_status

# 监听起飞许可
ros2 topic echo /control_function/can_takeoff
```

## 降级策略级别

| 级别 | 条件 | 策略 |
|------|------|------|
| 0 | 正常 | 无限�?|
| 1 | 中等风扰 (std>1.0) | 限�?.0 m/s |
| 2 | 强风�?姿态异�?低电�?| 保持位置 + 需要安全降�?|

## 注意事项

- 起飞前必须通过preflight_checks()检�?
- 飞行中每0.5秒进行一次周期性检�?
- 任何ERROR级别的问题都会阻止起�?
- 紧急情况自动触发EMERGENCY状�

