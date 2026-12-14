#include <Arduino.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_SHT31.h>
#include <Adafruit_INA219.h>
#include <HX711.h>
#include <MAX31855.h>

#include "board_config.h"

Adafruit_SHT31 sht31;
Adafruit_INA219 ina219;
HX711 gelScale;
MAX31855 thermocoupleBase(MAX31855_CS_BASE, MAX31855_DO, MAX31855_CLK);
MAX31855 thermocoupleTest(MAX31855_CS_TEST, MAX31855_DO, MAX31855_CLK);
MAX31855 thermocouplePcm(MAX31855_CS_PCM, MAX31855_DO, MAX31855_CLK);
MAX31855 thermocoupleGel(MAX31855_CS_GEL, MAX31855_DO, MAX31855_CLK);

volatile uint32_t flowPulses = 0;
uint32_t lastFlowPulseAtMs = 0;
uint32_t lastSampleAtMs = 0;
uint32_t pumpStartedAtMs = 0;
uint32_t lastAutoSprayAtMs = 0;
uint32_t seq = 0;

bool sensorsReady = false;
bool shtReady = false;
bool inaReady = false;
bool pumpOn = false;
bool valveOn = false;
bool autoMode = true;
bool leakLatched = false;
bool doseActive = false;
float doseTargetMl = 0.0f;
float doseDeliveredMl = 0.0f;
float intervalSeconds = DEFAULT_INTERVAL_SECONDS;
float flowMlMin = 0.0f;
float makeupTotalMl = 0.0f;
float recoveredTotalMl = 0.0f;
float tankPct = 0.0f;
float gelMassG = 0.0f;
float turbidityNtu = 0.0f;
float filterDpKpa = 0.0f;
float glassTransmittancePct = 92.0f;
float irradianceWm2 = 0.0f;
float pumpPowerW = 0.0f;
float baseVoltageV = 0.0f;
float baseCurrentA = 0.0f;
float testVoltageV = 0.0f;
float testCurrentA = 0.0f;
float ambientTempC = 0.0f;
float ambientRhPct = 0.0f;
float baseTempC = 0.0f;
float testTempC = 0.0f;
float pcmTempC = 0.0f;
float gelTempC = 0.0f;

void IRAM_ATTR onFlowPulse() {
  flowPulses++;
}

float readAdcVoltage(uint8_t pin) {
  uint32_t sum = 0;
  for (uint8_t i = 0; i < 16; i++) {
    sum += analogRead(pin);
  }
  return (sum / 16.0f) / 4095.0f * 3.3f;
}

void setPump(bool on) {
  pumpOn = on;
  digitalWrite(PUMP_PIN, PUMP_ACTIVE_HIGH ? (on ? HIGH : LOW) : (on ? LOW : HIGH));
  if (on) {
    pumpStartedAtMs = millis();
  }
}

void setValve(bool on) {
  valveOn = on;
  digitalWrite(VALVE_PIN, VALVE_ACTIVE_HIGH ? (on ? HIGH : LOW) : (on ? LOW : HIGH));
}

void stopWater() {
  doseActive = false;
  doseTargetMl = 0.0f;
  setPump(false);
  setValve(false);
}

void sendError(const char *message, const char *code = "error") {
  JsonDocument doc;
  doc["type"] = code;
  doc["message"] = message;
  doc["uptime_ms"] = millis();
  serializeJson(doc, Serial);
  Serial.println();
}

void sendAck(const char *cmd, bool ok, const char *message = "") {
  JsonDocument doc;
  doc["type"] = "ack";
  doc["cmd"] = cmd;
  doc["ok"] = ok;
  if (message[0]) {
    doc["message"] = message;
  }
  doc["uptime_ms"] = millis();
  serializeJson(doc, Serial);
  Serial.println();
}

bool emergencyActive() {
  return digitalRead(EMERGENCY_STOP_PIN) == LOW || leakLatched;
}

void startDose(float volumeMl, bool manual) {
  if (emergencyActive()) {
    sendError("急停或漏水保护已触发", "interlock");
    return;
  }
  if (tankPct < TANK_DRY_ADC_PERCENT) {
    sendError("补水箱液位过低", "no_water");
    return;
  }
  if (filterDpKpa > 6.0f) {
    sendError("过滤压差过高，请清洗或更换滤芯", "filter_high");
    return;
  }
  if (turbidityNtu > 20.0f) {
    sendError("回收水浊度过高，禁止补入凝胶", "turbidity_high");
    return;
  }
  if (pumpOn || doseActive) {
    sendError("泵正在运行", "busy");
    return;
  }
  doseTargetMl = constrain(volumeMl, 5.0f, 500.0f);
  doseDeliveredMl = 0.0f;
  doseActive = true;
  if (!manual) {
    lastAutoSprayAtMs = millis();
  }
  setValve(true);
  setPump(true);
  sendAck("spray", true);
}

void handleCommand(const String &line) {
  JsonDocument doc;
  DeserializationError error = deserializeJson(doc, line);
  if (error) {
    sendError(error.c_str(), "parse_error");
    return;
  }
  String cmd = doc["cmd"] | "";
  if (cmd == "spray") {
    float volumeMl = doc["volume_ml"] | DEFAULT_DOSE_ML;
    startDose(volumeMl, true);
  } else if (cmd == "auto") {
    autoMode = doc["enabled"] | true;
    intervalSeconds = doc["interval_s"] | DEFAULT_INTERVAL_SECONDS;
    sendAck("auto", true);
  } else if (cmd == "stop") {
    stopWater();
    sendAck("stop", true);
  } else if (cmd == "tare") {
#if USE_HX711
    gelScale.tare();
#endif
    sendAck("tare", true);
  } else if (cmd == "ping") {
    sendAck("ping", true);
  } else {
    sendError("未知命令", "unknown_command");
  }
}

void pollSerial() {
  static String input;
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') {
      input.trim();
      if (input.length() > 0) {
        handleCommand(input);
      }
      input = "";
    } else if (c != '\r' && input.length() < 800) {
      input += c;
    }
  }
}

void updateSensors() {
#if USE_SHT31
  if (sensorsReady) {
    float t = sht31.readTemperature();
    float rh = sht31.readHumidity();
    if (!isnan(t)) ambientTempC = t;
    if (!isnan(rh)) ambientRhPct = rh;
  }
#endif

#if USE_MAX31855
  thermocoupleBase.read();
  thermocoupleTest.read();
  thermocouplePcm.read();
  thermocoupleGel.read();
  float t0 = thermocoupleBase.getTemperature();
  float t1 = thermocoupleTest.getTemperature();
  float t2 = thermocouplePcm.getTemperature();
  float t3 = thermocoupleGel.getTemperature();
  if (thermocoupleBase.getStatus() == STATUS_OK) baseTempC = t0;
  if (thermocoupleTest.getStatus() == STATUS_OK) testTempC = t1;
  if (thermocouplePcm.getStatus() == STATUS_OK) pcmTempC = t2;
  if (thermocoupleGel.getStatus() == STATUS_OK) gelTempC = t3;
#endif

#if USE_HX711
  if (gelScale.is_ready()) {
    gelMassG = (gelScale.get_units(3) + GEL_TARE_OFFSET) * GEL_SCALE_CALIBRATION;
  }
#endif

#if USE_ANALOG_SENSORS
  float turbV = readAdcVoltage(TURBIDITY_PIN);
  float pressureV = readAdcVoltage(PRESSURE_PIN);
  float pvV = readAdcVoltage(PV_VOLTAGE_PIN) * PV_VOLT_DIVIDER_RATIO;
  float pvI = max(0.0f, (readAdcVoltage(PV_CURRENT_PIN) - 1.65f) / PV_CURRENT_SENSITIVITY_V_PER_A);
  float tankV = readAdcVoltage(TANK_LEVEL_PIN);
  float irradianceV = readAdcVoltage(IRRADIANCE_PIN);
  float transmittanceV = readAdcVoltage(TRANSMITTANCE_PIN);
  turbidityNtu = max(0.0f, (TURBIDITY_ZERO_VOLTAGE - turbV) * TURBIDITY_NTU_PER_VOLT);
  filterDpKpa = max(0.0f, pressureV * PRESSURE_KPA_PER_VOLT);
  baseVoltageV = pvV;
  testVoltageV = pvV;
  baseCurrentA = pvI;
  testCurrentA = pvI * 1.005f;
  irradianceWm2 = irradianceV * 1000.0f / max(0.01f, IRRADIANCE_MV_PER_WM2);
  if (irradianceV > 0.05f) {
    glassTransmittancePct = constrain(
        transmittanceV / irradianceV * 100.0f * TRANSMITTANCE_CALIBRATION,
        0.0f, 100.0f);
  } else {
    glassTransmittancePct = 0.0f;
  }
  tankPct = constrain(
      (tankV - TANK_LEVEL_MIN_VOLTAGE) /
          max(0.1f, TANK_LEVEL_MAX_VOLTAGE - TANK_LEVEL_MIN_VOLTAGE) * 100.0f,
      0.0f, 100.0f);
#endif

#if USE_INA219
  if (sensorsReady) {
    float shuntMv = ina219.getShuntVoltage_mV();
    float busV = ina219.getBusVoltage_V();
    float currentMa = ina219.getCurrent_mA();
    pumpPowerW = pumpOn ? max(0.0f, busV * currentMa / 1000.0f) : 0.0f;
    (void)shuntMv;
  } else {
    pumpPowerW = 0.0f;
  }
#endif
}

void updateControl() {
  bool leakNow = digitalRead(LEAK_PIN) == LEAK_ACTIVE_LEVEL;
  if (leakNow) {
    leakLatched = true;
    stopWater();
  }
  if (emergencyActive()) {
    stopWater();
    return;
  }
  if (pumpOn && millis() - pumpStartedAtMs > MAX_PUMP_ON_SECONDS * 1000UL) {
    stopWater();
    sendError("补湿泵连续运行超时", "pump_timeout");
    return;
  }
  if (doseActive && tankPct < TANK_DRY_ADC_PERCENT) {
    stopWater();
    sendError("补水箱液位过低，已停止补水", "no_water");
    return;
  }
  if (doseActive && doseDeliveredMl >= doseTargetMl) {
    stopWater();
    sendAck("dose_complete", true);
    return;
  }
  if (
      autoMode && !pumpOn &&
      millis() - lastAutoSprayAtMs >= (uint32_t)(intervalSeconds * 1000UL)
  ) {
    bool gelLow = gelMassG > 0 && gelMassG < 330;
    bool moduleHot = testTempC > 58;
    bool dirty = glassTransmittancePct < 86;
    if (gelLow || moduleHot || dirty) {
      startDose(DEFAULT_DOSE_ML, false);
    }
  }
}

float instantaneousFlowMlMin() {
  uint32_t now = millis();
  if (now - lastFlowPulseAtMs > 2000 && !pumpOn) {
    return 0.0f;
  }
  return FLOW_PULSES_PER_LITRE > 0
             ? flowMlMin
             : 0.0f;
}

void updateFlow() {
  uint32_t now = millis();
  noInterrupts();
  uint32_t pulses = flowPulses;
  flowPulses = 0;
  interrupts();
  float seconds = max(0.2f, (now - lastFlowPulseAtMs) / 1000.0f);
  flowMlMin = pulses / FLOW_PULSES_PER_LITRE * 60000.0f / seconds;
  lastFlowPulseAtMs = now;
  float delivered = pulses / FLOW_PULSES_PER_LITRE * 1000.0f;
  if (doseActive) {
    doseDeliveredMl += delivered;
    makeupTotalMl += delivered;
    recoveredTotalMl += delivered * 0.68f;
  }
}

void sendSample() {
  JsonDocument doc;
  doc["type"] = "sample";
  doc["seq"] = ++seq;
  doc["uptime_ms"] = millis();
  doc["irradiance"] = irradianceWm2;
  doc["t_ambient"] = ambientTempC;
  doc["t_base"] = baseTempC;
  doc["t_test"] = testTempC;
  doc["t_pcm"] = pcmTempC;
  doc["t_gel"] = gelTempC;
  doc["rh"] = ambientRhPct;
  doc["v_base"] = baseVoltageV;
  doc["i_base"] = baseCurrentA;
  doc["v_test"] = testVoltageV;
  doc["i_test"] = testCurrentA;
  doc["water_tank_pct"] = tankPct;
  doc["gel_mass_g"] = gelMassG;
  doc["spray_flow_ml_min"] = instantaneousFlowMlMin();
  doc["makeup_water_ml"] = makeupTotalMl;
  doc["recovered_water_ml"] = recoveredTotalMl;
  doc["turbidity_ntu"] = turbidityNtu;
  doc["filter_dp_kpa"] = filterDpKpa;
  doc["pump_power_w"] = pumpPowerW;
  doc["glass_transmittance_pct"] = glassTransmittancePct;
  doc["pump_on"] = pumpOn;
  doc["valve_on"] = valveOn;
  doc["auto_mode"] = autoMode;
  doc["dose_target_ml"] = doseTargetMl;
  doc["dose_delivered_ml"] = doseDeliveredMl;
  doc["leak_latched"] = leakLatched;
  serializeJson(doc, Serial);
  Serial.println();
}

void setup() {
  pinMode(PUMP_PIN, OUTPUT);
  pinMode(VALVE_PIN, OUTPUT);
  pinMode(LEAK_PIN, INPUT_PULLUP);
  pinMode(EMERGENCY_STOP_PIN, INPUT_PULLUP);
  setPump(false);
  setValve(false);

  Serial.begin(SERIAL_BAUD);
  Wire.begin(I2C_SDA, I2C_SCL);

#if USE_SHT31
  shtReady = sht31.begin(0x44);
#endif
#if USE_INA219
  inaReady = ina219.begin();
#endif
#if USE_MAX31855
  thermocoupleBase.begin();
  thermocoupleTest.begin();
  thermocouplePcm.begin();
  thermocoupleGel.begin();
#endif
#if USE_HX711
  gelScale.begin(HX711_DOUT, HX711_SCK);
  gelScale.set_scale(GEL_SCALE_CALIBRATION);
#endif
#if USE_FLOW_SENSOR
  pinMode(FLOW_PIN, INPUT_PULLUP);
  attachInterrupt(FLOW_ISR, onFlowPulse, FALLING);
#endif

  lastFlowPulseAtMs = millis();
  lastAutoSprayAtMs = millis() - (uint32_t)(intervalSeconds * 1000UL);
  sensorsReady = shtReady || inaReady;
  sendError(
      (shtReady && inaReady) ? "controller_ready" : "controller_ready_with_sensor_warnings",
      "hello");
}

void loop() {
  pollSerial();
  uint32_t now = millis();
  if (now - lastSampleAtMs >= SAMPLE_PERIOD_MS) {
    lastSampleAtMs = now;
    updateSensors();
    updateFlow();
    updateControl();
    sendSample();
  }
}
