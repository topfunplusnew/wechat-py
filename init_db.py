#!/usr/bin/env python3
"""
数据库初始化脚本
用于创建和初始化项目所需的数据库文件
"""

import sys
import os
import logging

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(__file__))

from utils.sqlite import SQLiteDB
from utils.wechat_db import WeChatDB

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def init_databases():
    """初始化所有数据库"""
    
    print("🚀 开始初始化数据库...")
    
    # 1. 初始化基础SQLite数据库
    print("\n📦 初始化基础数据库...")
    try:
        # 在data目录下创建数据库
        base_db = SQLiteDB("data/app.db")
        tables = base_db.get_tables()
        print(f"✅ 基础数据库创建成功，包含表: {', '.join(tables)}")
        base_db.close()
    except Exception as e:
        print(f"❌ 基础数据库初始化失败: {str(e)}")
        return False
    
    # 2. 初始化企业微信数据库
    print("\n💬 初始化企业微信数据库...")
    try:
        wechat_db = WeChatDB("data/wechat_data.db")
        tables = wechat_db.db.get_tables()
        print(f"✅ 企业微信数据库创建成功，包含表: {', '.join(tables)}")
        
        # 显示表结构信息
        for table in tables:
            table_info = wechat_db.db.get_table_info(table)
            columns = [f"{col['name']}({col['type']})" for col in table_info]
            print(f"   📋 {table}: {', '.join(columns)}")
        
        wechat_db.close()
    except Exception as e:
        print(f"❌ 企业微信数据库初始化失败: {str(e)}")
        return False
    
    print("\n🎉 所有数据库初始化完成!")
    return True

def check_database_status():
    """检查数据库状态"""
    
    print("\n📊 检查数据库状态...")
    
    # 检查数据库文件
    db_files = [
        "data/app.db",
        "data/wechat_data.db"
    ]
    
    for db_file in db_files:
        if os.path.exists(db_file):
            file_size = os.path.getsize(db_file)
            print(f"✅ {db_file}: 存在 ({file_size} bytes)")
        else:
            print(f"❌ {db_file}: 不存在")
    
    # 检查数据目录
    data_dir = "data"
    if os.path.exists(data_dir):
        files = os.listdir(data_dir)
        print(f"📁 数据目录内容: {', '.join(files) if files else '空'}")
    else:
        print("📁 数据目录: 不存在")

def main():
    """主函数"""
    
    print("=" * 60)
    print("📚 企业微信应用数据库初始化工具")
    print("=" * 60)
    
    # 检查初始状态
    check_database_status()
    
    # 初始化数据库
    success = init_databases()
    
    if success:
        # 再次检查状态
        check_database_status()
        
        print("\n✨ 数据库初始化完成，您可以开始使用了!")
        print("\n使用示例:")
        print("```python")
        print("from utils.sqlite import get_db_instance")
        print("from utils.wechat_db import get_wechat_db")
        print("")
        print("# 使用基础数据库")
        print("db = get_db_instance('data/app.db')")
        print("")
        print("# 使用企业微信数据库")
        print("wechat_db = get_wechat_db('data/wechat_data.db')")
        print("```")
    else:
        print("\n💥 数据库初始化失败，请检查错误信息!")
        sys.exit(1)

if __name__ == "__main__":
    main()
