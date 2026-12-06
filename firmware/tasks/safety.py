"""Local safety decisions and synchronous actuator updates."""
import uasyncio as asyncio
from machine import Pin
from time import ticks_diff, ticks_ms, ticks_us

from .. import pins
from ..drivers.button import Button
from ..drivers.buzzer import Buzzer
from ..drivers.rgb import RGB
from ..drivers.servo import Servo
from ..safety_logic import SafetyMachine

_outputs = None


def force_safe():
    """Best-effort synchronous safe outputs for fatal safety-task errors."""
    if _outputs:
        servo, buzzer, rgb = _outputs
        servo.set_angle(servo.SAFE)
        buzzer.on()
        rgb.red()


def _apply(state_name, servo, buzzer, rgb):
    # Keep this order: actuator, audible alarm, visible alarm.
    if state_name == SafetyMachine.CRITICAL:
        servo.set_angle(servo.SAFE)
        buzzer.on()
        rgb.red()
    elif state_name == SafetyMachine.WARNING:
        servo.set_angle(servo.OPERATING)
        buzzer.off()
        rgb.orange()
    else:
        servo.set_angle(servo.OPERATING)
        buzzer.off()
        rgb.green()


async def task_safety(state, watchdog=None, config_data=None):
    global _outputs
    servo = Servo(pins.SERVO)
    buzzer = Buzzer(pins.BUZZER)
    rgb = RGB(pins.RGB_R, pins.RGB_G, pins.RGB_B)
    _outputs = (servo, buzzer, rgb)
    button = Button(pins.BUTTON)
    from ..thresholds import Thresholds
    machine = SafetyMachine(Thresholds(config_data))
    state.safety_machine = machine
    _apply(SafetyMachine.NORMAL, servo, buzzer, rgb)
    warning_on = False
    warning_changed = ticks_ms()
    button_was_pressed = False
    try:
        while True:
            # A short timeout lets the same highest-priority loop poll GPIO 4.
            try:
                await asyncio.wait_for_ms(state.new_sample.wait(), 20)
            except asyncio.TimeoutError:
                pass
            if state.new_sample.is_set():
                state.new_sample.clear()
                sample = state.sample()
                current, event = machine.update(sample, state.last_sample_ms)
                if event:
                    # No await between decision and all three output calls.
                    _apply(current, servo, buzzer, rgb)
                    done_us = ticks_us()
                    reaction = ticks_diff(done_us, state.sample_acquired_us)
                    state.reaction_us = reaction
                    state.reaction_times_us.append(reaction)
                    state.safety_state = current
                    state.fault_type = event["fault_type"]
                    state.fault_value = event["value"]
                    state.state_changed.set()
                    print("SAFETY {} {} value={} reaction={} us".format(
                        current, event["fault_type"], event["value"], reaction))

            now = ticks_ms()
            if machine.state == SafetyMachine.WARNING and ticks_diff(now, warning_changed) >= 500:
                warning_on = not warning_on
                buzzer.on() if warning_on else buzzer.off()
                warning_changed = now
            elif machine.state != SafetyMachine.WARNING:
                warning_on = False

            # Watchdog reflects safety-loop liveness, never sensor/network success.
            if watchdog:
                watchdog.feed()

            pressed = button.is_pressed()
            if pressed and not button_was_pressed:
                accepted, reason = machine.request_reset("button")
                print("RESET", accepted, reason)
                if accepted:
                    _apply(SafetyMachine.NORMAL, servo, buzzer, rgb)
                    state.safety_state = SafetyMachine.NORMAL
                    state.fault_type = state.fault_value = None
                    state.state_changed.set()
                    warning_changed = ticks_ms()
            button_was_pressed = pressed
    finally:
        # Keep actuator references available to main's fail-safe exception path.
        pass
