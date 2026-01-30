# -*- coding: utf-8 -*-
"""
简单命令行测试程序
用于快速测试MODBUS连接
"""

from pymodbus.client import ModbusTcpClient
import time


def simple_modbus_test():
    """简单的MODBUS测试"""
    print("=== S7-1200 MODBUS TCP 简单测试 ===")

    # PLC配置
    plc_ip = "192.168.0.3"
    port = 502
    unit_id = 1

    print(f"尝试连接 {plc_ip}:{port}...")

    try:
        # 创建客户端
        client = ModbusTcpClient(
            host=plc_ip,
            port=port,
            timeout=5,
            retries=3
        )

        # 连接
        if client.connect():
            print("✅ 连接成功!")

            # 测试不同的读取方法
            print("\n1. 测试读取离散输入 (I区)...")
            try:
                # 读取8个离散输入 (I0.0 - I0.7)
                result = client.read_discrete_inputs(0, 8, slave=unit_id)
                if not result.isError():
                    bits = result.bits[:8]
                    print(f"   离散输入值: {bits}")
                    print(f"   I0.1的值: {bits[1] if len(bits) > 1 else 'N/A'}")
                else:
                    print(f"   读取失败: {result}")
            except Exception as e:
                print(f"   读取离散输入失败: {e}")

            print("\n2. 测试读取输入寄存器...")
            try:
                # 读取输入寄存器
                result = client.read_input_registers(0, 1, slave=unit_id)
                if not result.isError():
                    register_value = result.registers[0]
                    print(f"   输入寄存器值: {register_value}")
                    print(f"   十六进制: 0x{register_value:04X}")
                    print(f"   二进制: {bin(register_value)}")

                    # 提取I0.1 (bit 1)
                    i0_1_value = (register_value >> 1) & 0x01
                    print(f"   I0.1的值: {i0_1_value}")
                else:
                    print(f"   读取失败: {result}")
            except Exception as e:
                print(f"   读取输入寄存器失败: {e}")

            print("\n3. 测试读取线圈 (Q区)...")
            try:
                # 读取8个线圈 (Q0.0 - Q0.7)
                result = client.read_coils(0, 8, slave=unit_id)
                if not result.isError():
                    coils = result.bits[:8]
                    print(f"   线圈值: {coils}")
                else:
                    print(f"   读取失败: {result}")
            except Exception as e:
                print(f"   读取线圈失败: {e}")

            print("\n4. 测试读取保持寄存器...")
            try:
                # 读取保持寄存器
                result = client.read_holding_registers(0, 2, slave=unit_id)
                if not result.isError():
                    registers = result.registers[:2]
                    print(f"   保持寄存器值: {registers}")
                else:
                    print(f"   读取失败: {result}")
            except Exception as e:
                print(f"   读取保持寄存器失败: {e}")

            # 断开连接
            client.close()
            print("\n🔌 已断开连接")

        else:
            print("❌ 连接失败，请检查:")
            print("   1. IP地址是否正确")
            print("   2. 网络是否连通")
            print("   3. PLC是否运行")
            print("   4. MODBUS服务器是否启用")

    except Exception as e:
        print(f"❌ 发生错误: {e}")

    print("\n测试完成")
    input("按回车键退出...")


if __name__ == "__main__":
    simple_modbus_test()