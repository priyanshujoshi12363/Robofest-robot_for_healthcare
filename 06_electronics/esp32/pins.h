#pragma once

#define PIN_I2C_SDA 7
#define PIN_I2C_SCL 8
#define I2C_FREQ_HZ 400000

#define PIN_ENC_FL_A 20
#define PIN_ENC_FL_B 21
#define PIN_ENC_RL_A 22
#define PIN_ENC_RL_B 23
#define PIN_ENC_FR_A 26
#define PIN_ENC_FR_B 27
#define PIN_ENC_RR_A 32
#define PIN_ENC_RR_B 33

#define PIN_MOTOR_EN 46
#define PIN_SERVO_OE 47

#define PIN_US_SEL_A0 2
#define PIN_US_SEL_A1 3
#define PIN_US_SEL_A2 4
#define PIN_US_TRIG 48
#define PIN_US_ECHO 5
#define US_ECHO_INVERTED 1

#define PIN_MCP_INTA 0

#define ADDR_PCA_SERVO 0x40
#define ADDR_PCA_MOTOR 0x41
#define ADDR_MCP23017 0x20
#define ADDR_ADS1115 0x48
#define ADDR_ICM20948 0x68
#define ADDR_ES8311 0x18

#define PCA_SERVO_FREQ_HZ 50
#define PCA_MOTOR_FREQ_HZ 1500

#define SERVO_L_YAW 0
#define SERVO_L_SHOULDER 1
#define SERVO_L_ELBOW 2
#define SERVO_L_WRIST 3
#define SERVO_L_GRIPPER 4
#define SERVO_R_YAW 8
#define SERVO_R_SHOULDER 9
#define SERVO_R_ELBOW 10
#define SERVO_R_WRIST 11
#define SERVO_R_GRIPPER 12

#define MOTOR_FL_A 0
#define MOTOR_FL_B 1
#define MOTOR_RL_A 2
#define MOTOR_RL_B 3
#define MOTOR_FR_A 4
#define MOTOR_FR_B 5
#define MOTOR_RR_A 6
#define MOTOR_RR_B 7

#define MCP_LINE_PORT_A 1
#define LINE_INVERTED 1
#define MCP_BTN_START 8
#define MCP_BTN_ARM 9
#define MCP_ESTOP_OK 10
#define MCP_LED_GREEN 11
#define MCP_LED_RED 12

#define ADS_CH_BATTERY 0
#define BATTERY_DIVIDER 4.7037f
#define BATTERY_LOW_V 9.9f
#define BATTERY_CUTOFF_V 9.3f

#define US_FRONT_L 0
#define US_FRONT_R 1
#define US_RIGHT_F 2
#define US_RIGHT_R 3
#define US_REAR_R 4
#define US_REAR_L 5
#define US_LEFT_R 6
#define US_LEFT_F 7

#define PI_LINK_BAUD 921600
#define PI_LINK_TIMEOUT_MS 300
