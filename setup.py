import os
import sys
import getpass
from typing import Dict, List, Optional
import argparse


def clear_screen():
    """清屏函数"""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_banner():
    """打印欢迎横幅"""
    print("=" * 70)
    print("🚀 Echo Enterprise 环境变量配置工具")
    print("=" * 70)
    print("此工具将帮助您配置企业微信各业务模块的环境变量")
    print("-" * 70)


def get_module_config():
    """获取各业务模块的配置信息"""
    return {
        "purchase": {
            "name": "采购业务",
            "vars": {
                "WECHAT_PURCHASE_TOKEN": "企业微信 Token",
                "WECHAT_PURCHASE_ENCODING_AES_KEY": "消息加密密钥",
                "WECHAT_PURCHASE_CORP_ID": "企业 ID"
            }
        },
        "sale": {
            "name": "销售业务",
            "vars": {
                "WECHAT_SALE_TOKEN": "企业微信 Token",
                "WECHAT_SALE_ENCODING_AES_KEY": "消息加密密钥",
                "WECHAT_SALE_CORP_ID": "企业 ID"
            }
        },
        "produce": {
            "name": "生产业务",
            "vars": {
                "WECHAT_PRODUCE_TOKEN": "企业微信 Token",
                "WECHAT_PRODUCE_ENCODING_AES_KEY": "消息加密密钥",
                "WECHAT_PRODUCE_CORP_ID": "企业 ID"
            }
        },
        "financial": {
            "name": "财务业务",
            "vars": {
                "WECHAT_FINANCIAL_TOKEN": "企业微信 Token",
                "WECHAT_FINANCIAL_ENCODING_AES_KEY": "消息加密密钥",
                "WECHAT_FINANCIAL_CORP_ID": "企业 ID"
            }
        }
    }


def setup_module_env(module: str, config: Dict) -> bool:
    """设置单个模块的环境变量"""
    print(f"\n📝 配置 {config['name']} 模块")
    print("=" * 50)

    env_values = {}

    for var_name, var_desc in config['vars'].items():
        current_value = os.getenv(var_name, "")

        if current_value:
            print(f"\n🔍 当前 {var_desc}: {var_name}")
            print(
                f"   现有值: {current_value[:10]}{'...' if len(current_value) > 10 else ''}")

            while True:
                choice = input("   是否保持现有值? (y/n/q退出): ").lower().strip()
                if choice == 'q':
                    return False
                elif choice == 'y':
                    env_values[var_name] = current_value
                    break
                elif choice == 'n':
                    break
                else:
                    print("   ❌ 请输入 y、n 或 q")

        if var_name not in env_values:
            while True:
                print(f"\n📋 请输入 {var_desc}: {var_name}")

                # 对敏感信息使用隐藏输入
                if "TOKEN" in var_name or "KEY" in var_name:
                    value = getpass.getpass("   值 (输入时不显示): ").strip()
                else:
                    value = input("   值: ").strip()

                if not value:
                    print("   ❌ 值不能为空，请重新输入")
                    continue

                # 确认输入
                print(
                    f"   您输入的值: {'*' * len(value) if 'TOKEN' in var_name or 'KEY' in var_name else value}")
                confirm = input("   确认此值? (y/n): ").lower().strip()

                if confirm == 'y':
                    env_values[var_name] = value
                    break
                elif confirm == 'n':
                    continue
                else:
                    print("   ❌ 请输入 y 或 n")

    # 设置环境变量
    print(f"\n✅ 正在设置 {config['name']} 模块环境变量...")
    for var_name, value in env_values.items():
        os.environ[var_name] = value
        print(f"   ✓ {var_name} 已设置")

    return True


def save_to_env_file(config: Dict):
    """保存环境变量到 .env 文件"""
    env_file_path = os.path.join(os.path.dirname(__file__), '.env')

    try:
        with open(env_file_path, 'w', encoding='utf-8') as f:
            f.write("# Echo Enterprise 环境变量配置\n")
            f.write("# 此文件由 setup.py 自动生成\n\n")

            for module_key, module_config in config.items():
                f.write(f"# {module_config['name']} 模块\n")
                for var_name in module_config['vars'].keys():
                    value = os.getenv(var_name, "")
                    if value:
                        f.write(f"{var_name}={value}\n")
                f.write("\n")

        print(f"✅ 环境变量已保存到: {env_file_path}")
        return True
    except Exception as e:
        print(f"❌ 保存 .env 文件失败: {e}")
        return False


def show_current_env():
    """显示当前环境变量状态"""
    config = get_module_config()

    print("\n📊 当前环境变量状态:")
    print("=" * 60)

    for module_key, module_config in config.items():
        print(f"\n🔧 {module_config['name']} 模块:")
        for var_name, var_desc in module_config['vars'].items():
            value = os.getenv(var_name, "")
            if value:
                display_value = value[:8] + "*" * \
                    (len(value) - 8) if len(value) > 8 else value
                print(f"   ✅ {var_name}: {display_value}")
            else:
                print(f"   ❌ {var_name}: 未设置")


def setup_all_modules():
    """设置所有模块的环境变量"""
    config = get_module_config()

    print("\n🚀 开始配置所有业务模块...")

    for module_key, module_config in config.items():
        if not setup_module_env(module_key, module_config):
            print("\n❌ 配置已取消")
            return False

    print("\n🎉 所有模块配置完成！")

    # 询问是否保存到文件
    while True:
        save_choice = input("\n💾 是否保存配置到 .env 文件? (y/n): ").lower().strip()
        if save_choice == 'y':
            save_to_env_file(config)
            break
        elif save_choice == 'n':
            print("⚠️  配置未保存到文件，重启后将丢失")
            break
        else:
            print("❌ 请输入 y 或 n")

    return True


def setup_single_module(module: str):
    """设置单个模块的环境变量"""
    config = get_module_config()

    if module not in config:
        print(f"❌ 未知模块: {module}")
        print(f"支持的模块: {', '.join(config.keys())}")
        return False

    if setup_module_env(module, config[module]):
        print(f"\n🎉 {config[module]['name']} 模块配置完成！")

        # 询问是否保存
        while True:
            save_choice = input("\n💾 是否保存配置到 .env 文件? (y/n): ").lower().strip()
            if save_choice == 'y':
                save_to_env_file(config)
                break
            elif save_choice == 'n':
                break
            else:
                print("❌ 请输入 y 或 n")

        return True

    return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Echo Enterprise 环境变量配置工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python setup.py                    # 交互式配置所有模块
  python setup.py --module purchase  # 只配置采购模块
  python setup.py --show            # 显示当前环境变量
  python setup.py --help            # 显示帮助信息
        """
    )

    parser.add_argument(
        '--module', '-m',
        choices=['purchase', 'sale', 'produce', 'financial'],
        help='指定要配置的业务模块'
    )

    parser.add_argument(
        '--show', '-s',
        action='store_true',
        help='显示当前环境变量状态'
    )

    args = parser.parse_args()

    clear_screen()
    print_banner()

    try:
        if args.show:
            show_current_env()
        elif args.module:
            setup_single_module(args.module)
        else:
            # 交互式菜单
            while True:
                print("\n🔧 请选择操作:")
                print("  1. 配置所有模块")
                print("  2. 配置单个模块")
                print("  3. 查看当前配置")
                print("  4. 退出")

                choice = input("\n请输入选项 (1-4): ").strip()

                if choice == '1':
                    setup_all_modules()
                    break
                elif choice == '2':
                    config = get_module_config()
                    print("\n可用模块:")
                    for i, (key, value) in enumerate(config.items(), 1):
                        print(f"  {i}. {value['name']} ({key})")

                    try:
                        module_choice = int(input("\n请选择模块 (1-4): ").strip())
                        if 1 <= module_choice <= len(config):
                            module_key = list(config.keys())[module_choice - 1]
                            setup_single_module(module_key)
                        else:
                            print("❌ 无效选择")
                    except ValueError:
                        print("❌ 请输入数字")
                elif choice == '3':
                    show_current_env()
                elif choice == '4':
                    print("\n👋 再见！")
                    break
                else:
                    print("❌ 无效选择，请输入 1-4")

    except KeyboardInterrupt:
        print("\n\n❌ 用户中断操作")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
