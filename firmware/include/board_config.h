#pragma once

#include <Arduino.h>

// I2C sensors
#define I2C_SDA 21
#define I2C_SCL 22
#define USE_SHT31 1
#define USE_INA219 1

// Four-channel K-type thermocouple acquisition (MAX31855, shared software SPI)
#define USE_MAX31855 1
#define MAX31855_CLK 16
#define MAX31855_DO 17
#define MAX31855_CS_BASE 4
#define MAX31855_CS_TEST 5
#define MAX31855_CS_PCM 15
#define MAX31855_CS_GEL 23

// Gel load cell (HX711)
#define USE_HX711 1
#define HX711_DOUT 32
#define HX711_SCK 33
#define GEL_SCALE_CALIBRATION 1.0f
#define GEL_TARE_OFFSET 0.0f

// Flow sensor: pulses per litre
#define USE_FLOW_SENSOR 1
#define FLOW_PIN 27
#define FLOW_PULSES_PER_LITRE 450.0f
constexpr uint8_t FLOW_ISR = digitalPinToInterrupt(FLOW_PIN);

// Analog sensors. ESP32 ADC values are converted to engineering units by
// project-specific calibration coefficients. Replace these values after
// calibrating against reference instruments.
#define USE_ANALOG_SENSORS 1
#define TURBIDITY_PIN 34
#define PRESSURE_PIN 35
#define PV_VOLTAGE_PIN 36
#define PV_CURRENT_PIN 39
#define TANK_LEVEL_PIN 25
#define IRRADIANCE_PIN 18
#define TRANSMITTANCE_PIN 19

#define TURBIDITY_ZERO_VOLTAGE 4.1f
#define TURBIDITY_NTU_PER_VOLT 24.0f
#define PRESSURE_KPA_PER_VOLT 20.0f
#define PV_VOLT_DIVIDER_RATIO 5.55f
#define PV_CURRENT_SENSITIVITY_V_PER_A 0.066f
#define TANK_LEVEL_MIN_VOLTAGE 0.7f
#define TANK_LEVEL_MAX_VOLTAGE 2.7f
#define IRRADIANCE_MV_PER_WM2 1.0f
#define TRANSMITTANCE_CALIBRATION 1.0f

// Water path actuators
#define PUMP_PIN 26
#define VALVE_PIN 13
#define PUMP_ACTIVE_HIGH 1
#define VALVE_ACTIVE_HIGH 1
#define LEAK_PIN 14
#define EMERGENCY_STOP_PIN 12

// Local safety limits
#define TANK_DRY_ADC_PERCENT 8.0f
#define LEAK_ACTIVE_LEVEL LOW
#define MAX_PUMP_ON_SECONDS 30UL
#define DEFAULT_DOSE_ML 30.0f
#define DEFAULT_INTERVAL_SECONDS 60UL
#define DEFAULT_FLOW_ML_MIN 180.0f

// Serial
#define SERIAL_BAUD 115200
#define SAMPLE_PERIOD_MS 1000UL
