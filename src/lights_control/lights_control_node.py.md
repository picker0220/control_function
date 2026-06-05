# 灯光控制模块 (lights_control_node.py)

## 文件说明

灯光控制节点，负责管理无人机的照明系统。支�?*自动补光**�?*低照度增�?*�?*按任�?模式联动开�?*等功能。根据环境光线、飞行状态、任务状态自动调节灯光亮度和工作模式�?

## 主要�?

### LightMode (枚举)
灯光工作模式�?
- `OFF` - 关闭
- `AUTO` - 自动模式（根据环境光调节�?
- `LOW` - 低亮度（30%�?
- `MEDIUM` - 中等亮度�?0%�?
- `HIGH` - 高亮度（100%�?
- `STROBE` - 闪烁模式（紧急警示）
- `PATROL` - 巡检模式（周期性变化）

### LightControllerNode(Node)
灯光控制主节�?

#### 核心属�?
- `light_mode` - 当前灯光模式
- `current_brightness` - 当前亮度�?.0-1.0�?
- `is_light_on` - 灯光开关状�?
- `ambient_light` - 环境光强度（lux�?
- `flight_mode` - 飞行模式
- `mission_active` - 任务是否激�?
- `emergency_active` - 紧急状�?

#### 亮度阈�?
```python
BRIGHTNESS_LOW = 0.3    # 低亮�?30%
BRIGHTNESS_MEDIUM = 0.6 # 中等亮度 60%
BRIGHTNESS_HIGH = 1.0   # 高亮�?100%
```

#### 环境光阈�?
```python
AUTO_THRESHOLD_HIGH = 100.0 lux  # 高于此值关闭补�?
AUTO_THRESHOLD_LOW = 30.0 lux    # 低于此值开启补�?
```

## 核心方法

### set_light_mode(mode: LightMode)
设置灯光模式

### auto_adjust_light()
根据环境光自动调节：
- 环境�?> 100 lux: 关闭补光
- 环境�?< 30 lux + 飞行�? 开启补光（60%�?
- 环境�?< 30 lux + 停机: 低亮度（30%�?

### execute_strobe()
执行闪烁模式�?
- 快速切换开�?
- 全亮度闪�?
- 用于紧急警�?

### execute_patrol_light()
执行巡检灯光模式�?
- 使用正弦函数周期性变化亮�?
- 50% + 30%*sin(t*2) 范围
- 用于跟拍补光

### send_light_command()
发送灯光命令到飞控�?
- 格式: `on|0.60` �?`off` �?`strobe`

## 联动逻辑

### 1. 环境光联�?
```
环境�?> 100 lux �?关闭补光
环境�?< 30 lux + HOVER/MISSION/TAKEOFF �?60%亮度
环境�?< 30 lux + 其他状�?�?30%亮度
```

### 2. 飞行状态联�?
```
TAKEOFF �?中等亮度
HOVER �?中等亮度
MISSION �?高亮�?
其他 �?低亮�?
```

### 3. 任务联动
```
mission_active=True + MISSION �?高亮�?
```

### 4. 紧急联�?
```
emergency_active=True �?闪烁模式（优先级最高）
```

## 订阅的话�?

| 话题�?| 类型 | 说明 |
|--------|------|------|
| `/oak/ambient/light` | Illuminance | 环境光强度（lux�?|
| `/control_function/flight_state` | String | 飞行状�?|
| `/control_function/lights/command` | String | 灯光控制命令 |
| `/control_function/mission/active` | Bool | 任务激活状�?|
| `/control_function/emergency/active` | Bool | 紧急状�?|

## 发布的话�?

| 话题�?| 类型 | 说明 |
|--------|------|------|
| `/mavros/led_control` | String | LED控制命令 |
| `/control_function/lights/brightness` | Float64 | 当前亮度状�?|

## 命令协议

| 命令 | 说明 |
|------|------|
| `off` | 关闭灯光 |
| `low` | 低亮度（30%�?|
| `medium` | 中等亮度�?0%�?|
| `high` | 高亮度（100%�?|
| `strobe` | 闪烁模式 |
| `patrol` | 巡检模式 |
| `auto` | 自动模式 |

## 使用示例

```bash
# 手动设置高亮�?
ros2 topic pub /control_function/lights/command std_msgs/String "data: high"

# 切换到闪烁模�?
ros2 topic pub /control_function/lights/command std_msgs/String "data: strobe"

# 切换到自动模�?
ros2 topic pub /control_function/lights/command std_msgs/String "data: auto"

# 监听亮度状�?
ros2 topic echo /control_function/lights/brightness
```

## 注意事项

- 需要飞控支持LED控制
- 闪烁模式会忽略其他设置，优先级最�?
- 自动模式需要环境光传感器支�?
- 亮度值范围：0.0-1.0

