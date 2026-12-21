# GTCRN 流式降噪对照样例

这里提供一段可独立复算的合成输入、对应的纯 C 输出、校验程序和长测摘要。适用于[这个 Cortex-M33 移植需求](https://github.com/Xiaobin-Rong/gtcrn/issues/99)。仓库只包含复核材料。推理内核、权重和固件单独保存。

## 复核一段音频

用 C99 编译器、Python 3、NumPy 和 ONNX Runtime 即可。测试使用 NumPy 2.3.5 和 ONNX Runtime 1.25.1。把官方 [gtcrn_simple.onnx](https://github.com/Xiaobin-Rong/gtcrn/blob/502ebfab64da7c4a9af78dcb9c6ceef1ebb01c73/stream/onnx_models/gtcrn_simple.onnx) 下载到当前目录。脚本会先核对模型的 SHA-256。

```sh
cc -std=c99 -O2 -Wall -Wextra -Werror -pedantic vector.c -o vector
./vector input > input.hex
./vector check < output.hex
python3 compare.py gtcrn_simple.onnx --input input.hex
```

1. [C 发生器](./vector.h)产生 40 帧三角波叠加伪随机噪声，末尾加一个零帧排出最后半窗。Python 用另一份实现独立重建输入并比较。
2. [output.hex](./output.hex) 是主机上纯 C 推理的 10,496 个输出值。每一行是一个 IEEE 754 单精度值的 8 位十六进制字。这个文本文件只存采样值。校验结果应为 `GT41 c3e34e4f`。
3. [对照程序](./compare.py)按每跳 256 样本推进官方模型，保留卷积、注意力和跨帧循环状态，再将输出还原成时域采样值。参考使用 16 kHz 单声道、512 点变换、周期 Hann 窗的平方根、50% 重叠，首帧左侧补 256 个零。参考和 C 输出保持同一延迟。

本机这组数据的最大绝对误差为 4.15 × 10⁻⁷，均方根误差为 7.39 × 10⁻⁸，相对 L2 误差为 1.61 × 10⁻⁶。可以用 `--output` 换入自己的输出。不同编译器或浮点运算顺序可能改变末位，此时优先看数值误差。样例判据为最大绝对误差不超过 10⁻⁵、相对 L2 误差不超过 10⁻⁴。

## 另做的移植测试

下列数据来自本地内核测试。上面的公开脚本可以独立复核 41 帧输出，与下表的完整移植测试分开记录。

| 项目 | 观察值 |
|---|---|
| [主机对照](./results.json) | 静音、脉冲、噪声、扫频和含间歇的谐波信号各 256 帧，合计 1,280 帧。最大音频绝对误差 5.04 × 10⁻⁷ |
| 复位与双路 | 共享一块工作区，分开保存流状态。两路交替和分别运行逐样本一致。输入输出复用通过 |
| Cortex-M33 | QEMU 11.1.4 的 MPS2-AN505，单精度硬浮点，41 帧连续运行两遍，每遍复位。主机和模拟器均得到 `c3e34e4f` |
| 运行内存 | 流状态 74,244 字节，共用工作区 23,048 字节。两者合计 97,292 字节，另需栈和输入输出缓冲 |
| 链接结果 | Apple Clang 21，C99，`-O3 -ffp-contract=off`。含启动及自测的 ELF 为 text 120,100、data 0、bss 98,320 字节。实验将数据放在模拟板的外部 SRAM 区域 |

流式接口每 16 ms 接收一帧。是否能在这个时间内算完，需要在指定主频、FPU、内存等待周期和音频中断负载下测量。尚未做物理板卡计时、功耗或真实录音听评。这里的误差以归一化浮点采样值计算，表示与参考实现的接近程度。

模型和网络结构归 [Rong Xiaobin 等原作者](https://github.com/Xiaobin-Rong/gtcrn)所有。样例使用合成信号，开发与验证由 OpenAI Codex 协助完成。
