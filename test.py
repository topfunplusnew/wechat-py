import os
import sys
from typing import Dict, List
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()


def check_env_variables() -> None:
    """校验所有业务模块的环境变量是否已经设置"""

    # 定义各个业务模块需要的环境变量
    env_variables: Dict[str, List[str]] = {
        "购买业务 (Purchase)": [
            "WECHAT_PURCHASE_TOKEN",
            "WECHAT_PURCHASE_ENCODING_AES_KEY",
            "WECHAT_PURCHASE_CORP_ID"
        ],
        "销售业务 (Sale)": [
            "WECHAT_SALE_TOKEN",
            "WECHAT_SALE_ENCODING_AES_KEY",
            "WECHAT_SALE_CORP_ID"
        ],
        "生产业务 (Produce)": [
            "WECHAT_PRODUCE_TOKEN",
            "WECHAT_PRODUCE_ENCODING_AES_KEY",
            "WECHAT_PRODUCE_CORP_ID"
        ],
        "财务业务 (Financial)": [
            "WECHAT_FINANCIAL_TOKEN",
            "WECHAT_FINANCIAL_ENCODING_AES_KEY",
            "WECHAT_FINANCIAL_CORP_ID"
        ]
    }

    missing_vars: List[str] = []
    module_status: Dict[str, bool] = {}

    print("=" * 60)
    print("企业微信应用环境变量校验")
    print("=" * 60)

    # 检查每个业务模块的环境变量
    for module_name, variables in env_variables.items():
        print(f"\n检查 {module_name} 模块:")
        print("-" * 40)

        module_missing = []
        for var in variables:
            value = os.getenv(var)
            if value is None or value.strip() == "":
                print(f"  ❌ {var}: 未设置")
                missing_vars.append(f"{module_name} - {var}")
                module_missing.append(var)
            else:
                # 对敏感信息进行脱敏显示
                if "TOKEN" in var or "KEY" in var:
                    display_value = value[:8] + "*" * \
                        (len(value) - 8) if len(value) > 8 else value
                else:
                    display_value = value
                print(f"  ✅ {var}: {display_value}")

        module_status[module_name] = len(module_missing) == 0

        if len(module_missing) == 0:
            print(f"  🟢 {module_name} 模块配置完整")
        else:
            print(f"  🔴 {module_name} 模块缺少 {len(module_missing)} 个环境变量")

    # 输出总结
    print("\n" + "=" * 60)
    print("校验结果总结:")
    print("=" * 60)

    complete_modules = [name for name,
                        status in module_status.items() if status]
    incomplete_modules = [name for name,
                          status in module_status.items() if not status]

    if complete_modules:
        print(f"✅ 配置完整的模块 ({len(complete_modules)}):")
        for module in complete_modules:
            print(f"   - {module}")

    if incomplete_modules:
        print(f"\n❌ 配置不完整的模块 ({len(incomplete_modules)}):")
        for module in incomplete_modules:
            print(f"   - {module}")

    if missing_vars:
        print(f"\n🚨 总共缺少 {len(missing_vars)} 个环境变量:")
        for var in missing_vars:
            print(f"   - {var}")

        print("\n💡 设置环境变量示例:")
        print("   Windows: set WECHAT_PURCHASE_TOKEN=your_token_here")
        print("   Linux/Mac: export WECHAT_PURCHASE_TOKEN=your_token_here")

        # 抛出异常
        raise EnvironmentError(f"缺少必要的环境变量，请设置后重试")
    else:
        print("\n🎉 所有环境变量都已正确设置！")
        print("✨ 系统可以正常启动")


def check_specific_module(module: str) -> None:
    """检查特定模块的环境变量"""
    module_vars = {
        "purchase": ["WECHAT_PURCHASE_TOKEN", "WECHAT_PURCHASE_ENCODING_AES_KEY", "WECHAT_PURCHASE_CORP_ID"],
        "sale": ["WECHAT_SALE_TOKEN", "WECHAT_SALE_ENCODING_AES_KEY", "WECHAT_SALE_CORP_ID"],
        "produce": ["WECHAT_PRODUCE_TOKEN", "WECHAT_PRODUCE_ENCODING_AES_KEY", "WECHAT_PRODUCE_CORP_ID"],
        "financial": ["WECHAT_FINANCIAL_TOKEN", "WECHAT_FINANCIAL_ENCODING_AES_KEY", "WECHAT_FINANCIAL_CORP_ID"]
    }

    if module.lower() not in module_vars:
        print(f"❌ 未知模块: {module}")
        print(f"支持的模块: {', '.join(module_vars.keys())}")
        return

    variables = module_vars[module.lower()]
    missing = []

    print(f"检查 {module.upper()} 模块环境变量:")
    for var in variables:
        if os.getenv(var) is None:
            print(f"  ❌ {var}: 未设置")
            missing.append(var)
        else:
            print(f"  ✅ {var}: 已设置")

    if missing:
        raise EnvironmentError(
            f"{module.upper()} 模块缺少环境变量: {', '.join(missing)}")
    else:
        print(f"✅ {module.upper()} 模块环境变量配置完整")


if __name__ == "__main__":
    try:
        if len(sys.argv) > 1:
            # 检查特定模块
            check_specific_module(sys.argv[1])
        else:
            # 检查所有模块
            check_env_variables()
    except EnvironmentError as e:
        print(f"\n💥 {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 检查过程中发生错误: {e}")
        sys.exit(1)
