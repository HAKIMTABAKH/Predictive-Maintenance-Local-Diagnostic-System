// BME280 register-level Wokwi model.
// Register layout and compensation coefficients follow the Bosch BME280 datasheet.
#include <stdint.h>
#include <string.h>
#include "wokwi-api.h"

#define REG_ID 0xD0
#define REG_RESET 0xE0
#define REG_CTRL_HUM 0xF2
#define REG_STATUS 0xF3
#define REG_CTRL_MEAS 0xF4
#define REG_CONFIG 0xF5
#define REG_DATA 0xF7

typedef struct {
  uint8_t regs[256];
  uint8_t pointer;
  uint8_t write_state;
  uint32_t temp_attr, hum_attr, press_attr;
} bme280_t;

// Calibration values are plausible signed/unsigned factory-trim values.
// ADC values are encoded in the Bosch 20-bit temperature/pressure and 16-bit
// humidity formats. The default sample is 25.0 C, 50.0% RH, 101325 Pa.
static void put_u16(bme280_t *s, uint8_t reg, uint16_t v) {
  s->regs[reg] = (uint8_t)v;
  s->regs[(uint8_t)(reg + 1)] = (uint8_t)(v >> 8);
}
static void put_s16(bme280_t *s, uint8_t reg, int16_t v) { put_u16(s, reg, (uint16_t)v); }
static void put_u20(bme280_t *s, uint8_t reg, uint32_t v) {
  s->regs[reg] = (uint8_t)(v >> 12);
  s->regs[(uint8_t)(reg + 1)] = (uint8_t)(v >> 4);
  s->regs[(uint8_t)(reg + 2)] = (uint8_t)((v & 0x0f) << 4);
}

static double unsigned_cal(bme280_t *s, uint8_t reg) {
  return (double)(s->regs[reg] | ((uint16_t)s->regs[(uint8_t)(reg + 1)] << 8));
}
static double signed_cal(bme280_t *s, uint8_t reg) {
  return (double)(int16_t)(s->regs[reg] | ((uint16_t)s->regs[(uint8_t)(reg + 1)] << 8));
}

// Bosch floating-point compensation equations. Return calibrated °C and t_fine.
static double temperature_from_adc(bme280_t *s, uint32_t adc, double *fine) {
  double v1 = ((double)adc / 16384.0 - unsigned_cal(s, 0x88) / 1024.0) * signed_cal(s, 0x8A);
  double v2 = (((double)adc / 131072.0 - unsigned_cal(s, 0x88) / 8192.0) *
               ((double)adc / 131072.0 - unsigned_cal(s, 0x88) / 8192.0)) * signed_cal(s, 0x8C);
  *fine = v1 + v2;
  return *fine / 5120.0;
}

static double pressure_from_adc(bme280_t *s, uint32_t adc, double fine) {
  double v1 = fine / 2.0 - 64000.0;
  double v2 = v1 * v1 * signed_cal(s, 0x98) / 32768.0;
  v2 += v1 * signed_cal(s, 0x96) * 2.0;
  v2 = v2 / 4.0 + signed_cal(s, 0x94) * 65536.0;
  v1 = (signed_cal(s, 0x92) * v1 * v1 / 524288.0 + signed_cal(s, 0x90) * v1) / 524288.0;
  v1 = (1.0 + v1 / 32768.0) * unsigned_cal(s, 0x8E);
  if (v1 == 0.0) return 0.0;
  double p = (1048576.0 - adc - v2 / 4096.0) * 6250.0 / v1;
  v1 = signed_cal(s, 0x9E) * p * p / 2147483648.0;
  v2 = p * signed_cal(s, 0x9C) / 32768.0;
  p += (v1 + v2 + signed_cal(s, 0x9A)) / 16.0;
  return p;
}

static double humidity_from_adc(bme280_t *s, uint16_t adc, double fine) {
  double h1 = s->regs[0xA1];
  double h2 = (int16_t)(s->regs[0xE1] | ((uint16_t)s->regs[0xE2] << 8));
  double h3 = s->regs[0xE3];
  int16_t h4 = (int16_t)((((int16_t)(int8_t)s->regs[0xE4]) << 4) | (s->regs[0xE5] & 0x0f));
  int16_t h5 = (int16_t)((((int16_t)(int8_t)s->regs[0xE6]) << 4) | (s->regs[0xE5] >> 4));
  int8_t h6 = (int8_t)s->regs[0xE7];
  double x = fine - 76800.0;
  x = ((adc - (h4 * 64.0 + h5 / 16384.0 * x)) *
       (h2 / 65536.0 * (1.0 + h6 / 67108864.0 * x * (1.0 + h3 / 67108864.0 * x))));
  x *= (1.0 - h1 * x / 524288.0);
  if (x < 0.0) x = 0.0;
  if (x > 100.0) x = 100.0;
  return x;
}

static uint32_t inverse_temperature(bme280_t *s, double target, double *fine) {
  uint32_t lo = 0, hi = 1048575;
  for (int i = 0; i < 21; i++) {
    uint32_t mid = lo + (hi - lo) / 2;
    double f;
    if (temperature_from_adc(s, mid, &f) < target) lo = mid + 1;
    else hi = mid;
  }
  temperature_from_adc(s, lo, fine);
  return lo;
}

static uint32_t inverse_pressure(bme280_t *s, double target, double fine) {
  uint32_t lo = 0, hi = 1048575;
  for (int i = 0; i < 21; i++) {
    uint32_t mid = lo + (hi - lo) / 2;
    if (pressure_from_adc(s, mid, fine) > target) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

static uint16_t inverse_humidity(bme280_t *s, double target, double fine) {
  uint32_t lo = 0, hi = 65535;
  for (int i = 0; i < 16; i++) {
    uint32_t mid = lo + (hi - lo) / 2;
    if (humidity_from_adc(s, (uint16_t)mid, fine) < target) lo = mid + 1;
    else hi = mid;
  }
  return (uint16_t)lo;
}

static void update_measurement(bme280_t *s) {
  double fine;
  double temp = attr_read_float(s->temp_attr);
  double humidity = attr_read_float(s->hum_attr);
  double pressure = attr_read_float(s->press_attr);
  if (temp < -40.0) temp = -40.0;
  if (temp > 85.0) temp = 85.0;
  if (humidity < 0.0) humidity = 0.0;
  if (humidity > 100.0) humidity = 100.0;
  if (pressure < 30000.0) pressure = 30000.0;
  if (pressure > 110000.0) pressure = 110000.0;
  uint32_t adc_t = inverse_temperature(s, temp, &fine);
  uint32_t adc_p = inverse_pressure(s, pressure, fine);
  uint16_t adc_h = inverse_humidity(s, humidity, fine);
  put_u20(s, REG_DATA, adc_p);
  put_u20(s, REG_DATA + 3, adc_t);
  s->regs[REG_DATA + 6] = (uint8_t)(adc_h >> 8);
  s->regs[REG_DATA + 7] = (uint8_t)adc_h;
}

static void reset_registers(bme280_t *s) {
  memset(s->regs, 0, sizeof(s->regs));
  s->regs[REG_ID] = 0x60;
  // Bosch-style trim block (T1..T3, P1..P9, H1..H6).
  put_u16(s, 0x88, 27504); put_s16(s, 0x8A, 26435); put_s16(s, 0x8C, -1000);
  put_u16(s, 0x8E, 36477); put_s16(s, 0x90, -10685); put_s16(s, 0x92, 3024);
  put_s16(s, 0x94, 2855); put_s16(s, 0x96, 140); put_s16(s, 0x98, -7);
  put_s16(s, 0x9A, 15500); put_s16(s, 0x9C, -14600); put_s16(s, 0x9E, 6000);
  s->regs[0xA1] = 75;
  put_s16(s, 0xE1, 362); s->regs[0xE3] = 0;
  s->regs[0xE4] = 0x14; s->regs[0xE5] = 0x2e; s->regs[0xE6] = 0x03;
  s->regs[0xE7] = 30;
  s->regs[REG_STATUS] = 0;
  s->regs[REG_CTRL_HUM] = 0;
  s->regs[REG_CTRL_MEAS] = 0;
  s->regs[REG_CONFIG] = 0;
}

static bool on_connect(void *user_data, uint32_t address, bool read) {
  bme280_t *s = user_data;
  (void)address;
  s->write_state = read ? 0 : 1;
  return true;
}

static uint8_t on_read(void *user_data) {
  bme280_t *s = user_data;
  if (s->pointer == REG_DATA && (s->regs[REG_CTRL_MEAS] & 3) != 0) {
    update_measurement(s);
  }
  uint8_t value = s->regs[s->pointer];
  s->pointer++;
  return value;
}

static bool on_write(void *user_data, uint8_t value) {
  bme280_t *s = user_data;
  if (s->write_state) {
    s->pointer = value;
    s->write_state = 0;
    return true;
  }
  uint8_t reg = s->pointer++;
  if (reg == REG_RESET && value == 0xB6) {
    reset_registers(s);
    update_measurement(s);
    return true;
  }
  // Calibration and chip-ID registers are read-only.
  if (reg >= 0x88 && reg <= 0xA1) return true;
  if (reg >= 0xE1 && reg <= 0xE7) return true;
  if (reg == REG_ID || reg == REG_STATUS) return true;
  s->regs[reg] = value;
  return true;
}

static void on_disconnect(void *user_data) { (void)user_data; }

void chip_init(void) {
  static bme280_t sensor;
  reset_registers(&sensor);
  sensor.temp_attr = attr_init_float("temperature", 25.0f);
  sensor.hum_attr = attr_init_float("humidity", 50.0f);
  sensor.press_attr = attr_init_float("pressure", 101325.0f);
  update_measurement(&sensor);
  static const i2c_config_t config = {
    .address = 0x76,
    .scl = NO_PIN,
    .sda = NO_PIN,
    .connect = on_connect,
    .read = on_read,
    .write = on_write,
    .disconnect = on_disconnect,
    .user_data = &sensor,
  };
  // SDA/SCL are resolved by pin_init at chip creation.
  i2c_config_t bus = config;
  bus.scl = pin_init("SCL", INPUT_PULLUP);
  bus.sda = pin_init("SDA", INPUT_PULLUP);
  i2c_init(&bus);
}
