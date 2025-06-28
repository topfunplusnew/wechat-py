#!/bin/bash

# 检查传入的参数
case "$1" in
    "financial")
        echo "启动 app-financial.py..."
        python app-financial.py
        ;;
    "produce")
        echo "启动 app-produce.py..."
        python app-produce.py
        ;;
    "purchase")
        echo "启动 app-purchase.py..."
        python app-purchase.py
        ;;
    "sale")
        echo "启动 app-sale.py..."
        python app-sale.py
        ;;
    *)
        echo "使用方式: $0 {financial|produce|purchase|sale}"
        echo "示例: docker run <你的镜像名称> financial"
        exit 1
        ;;
esac