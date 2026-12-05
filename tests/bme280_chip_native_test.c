/* Native callback-level regression test for the custom-chip register model. */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "../chips/bme280.chip.c"

static i2c_config_t captured_bus;
static double inputs[] = {25.0, 50.0, 101325.0};

pin_t pin_init(const char *name, uint32_t mode) { (void)name; (void)mode; return 1; }
i2c_dev_t i2c_init(const i2c_config_t *cfg) { captured_bus = *cfg; return 1; }
uint32_t attr_init_float(const char *name, float value) {
  (void)value;
  if (strcmp(name, "temperature") == 0) return 1;
  if (strcmp(name, "humidity") == 0) return 2;
  return 3;
}
float attr_read_float(uint32_t id) { return (float)inputs[id - 1]; }
void timer_start_ns_d(uint32_t timer, double nanos, bool repeat) { (void)timer; (void)nanos; (void)repeat; }
double get_sim_nanos_d(void) { return 0.0; }

static void write_register(uint8_t reg, uint8_t value) {
  assert(captured_bus.connect(captured_bus.user_data, 0x76, false));
  assert(captured_bus.write(captured_bus.user_data, reg));
  assert(captured_bus.write(captured_bus.user_data, value));
  captured_bus.disconnect(captured_bus.user_data);
}
static void read_registers(uint8_t reg, uint8_t *buf, unsigned count) {
  assert(captured_bus.connect(captured_bus.user_data, 0x76, false));
  assert(captured_bus.write(captured_bus.user_data, reg));
  captured_bus.disconnect(captured_bus.user_data);
  assert(captured_bus.connect(captured_bus.user_data, 0x76, true));
  for (unsigned i = 0; i < count; i++) buf[i] = captured_bus.read(captured_bus.user_data);
  captured_bus.disconnect(captured_bus.user_data);
}
static void check_sample(double expected_t, double expected_h, double expected_p) {
  uint8_t raw[8];
  read_registers(REG_DATA, raw, sizeof(raw));
  uint32_t p = (uint32_t)raw[0] << 12 | (uint32_t)raw[1] << 4 | raw[2] >> 4;
  uint32_t t = (uint32_t)raw[3] << 12 | (uint32_t)raw[4] << 4 | raw[5] >> 4;
  uint16_t h = (uint16_t)raw[6] << 8 | raw[7];
  bme280_t *s = captured_bus.user_data;
  double fine;
  double temperature = temperature_from_adc(s, t, &fine);
  double pressure = pressure_from_adc(s, p, fine);
  double humidity = humidity_from_adc(s, h, fine);
  printf("T=%.3f C RH=%.3f %% P=%.1f Pa\n", temperature, humidity, pressure);
  assert(fabs(temperature - expected_t) <= 0.05);
  assert(fabs(humidity - expected_h) <= 0.2);
  assert(fabs(pressure - expected_p) <= 10.0);
}
int main(void) {
  chip_init();
  assert(captured_bus.address == 0x76);
  uint8_t id;
  read_registers(REG_ID, &id, 1);
  assert(id == 0x60);
  write_register(REG_CTRL_MEAS, 0x27);
  write_register(REG_RESET, 0xB6);
  uint8_t ctrl;
  read_registers(REG_CTRL_MEAS, &ctrl, 1);
  assert(ctrl == 0);
  write_register(REG_CTRL_HUM, 1);
  write_register(REG_CTRL_MEAS, 0x27);
  check_sample(25.0, 50.0, 101325.0);
  inputs[0] = 32.5; inputs[1] = 70.0; inputs[2] = 99000.0;
  check_sample(32.5, 70.0, 99000.0);
  puts("PASS: I2C pointer/repeated-start, chip ID, and compensated samples");
  return 0;
}
