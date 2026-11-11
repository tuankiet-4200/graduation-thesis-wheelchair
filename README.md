# Graduation Thesis — STM32F407 Wheelchair Model

## Project

Thiết kế mô hình xe lăn điều khiển bằng cử chỉ tay và
giọng nói trên STM32F407, tích hợp giám sát và xử lý lỗi.

## Hardware

- STM32F407: Central controller
- ESP32 #1: Hand gesture transmitter
- ESP32 #2: ESP-NOW receiver / UART bridge
- GA12-N20 encoder motors: Planned, not yet integrated

## Firmware

- firmware/stm32_controller
- firmware/esp32_hand
- firmware/esp32_bridge

## Current Status

See PROJECT_STATUS.md.

## Development Tools

- Ubuntu Linux
- STM32CubeIDE
- ESP-IDF
- VS Code + Codex
- Git
