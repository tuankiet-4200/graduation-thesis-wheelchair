# TIM HAL cho M6.1

Bản sao **không chỉnh sửa** từ package cài tại
`~/STM32Cube/Repository/STM32Cube_FW_F4_V1.28.3/Drivers/STM32F4xx_HAL_Driver/`.
HAL version 1.8.5, tương ứng project hiện có. Giữ license gốc trong `LICENSE.txt`.
Chỉ source entry `M6Bench` của profile M6 mới compile các file này;
`HAL_TIM_MODULE_ENABLED` chỉ được define trong profile M6, không sửa HAL config chung.

SHA-256:

```text
63f00354e2a5e8d3a8d211fc736517273e12b99a1eb782aa7a2670cb1264a16d  Inc/stm32f4xx_hal_tim.h
aa6695d64677e8a7b46d719da3d81049290f42383c17e76271605bc68143fd1e  Inc/stm32f4xx_hal_tim_ex.h
a7dea3b10a771a380915007b9ece123654c6bd2a40f611102220df9bfdd143e4  Src/stm32f4xx_hal_tim.c
4471b582d56545fbd48725401249b4a2a728ccc0d933b3f1a02e2b09dda8d8fa  Src/stm32f4xx_hal_tim_ex.c
```
