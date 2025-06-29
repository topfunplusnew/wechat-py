#!/usr/bin/env python3
"""
测试异步功能的脚本
"""

import time
import threading
from utils.make import connect_make
from utils.enums import BusinessType, WebhookAddress
import utils.res as result
import asyncio

def run_async_task(coro):
    """在新线程中运行异步任务"""
    def run_in_thread():
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(coro)
            loop.close()
            print(f"[{threading.current_thread().name}] 异步任务完成")
        except Exception as e:
            print(f"[{threading.current_thread().name}] 异步任务执行失败: {str(e)}")
    
    thread = threading.Thread(target=run_in_thread, daemon=True)
    thread.start()
    print(f"[{threading.current_thread().name}] 启动异步任务线程: {thread.name}")
    return thread

def test_async_execution():
    """测试异步执行功能"""
    print("=== 开始测试异步执行 ===")
    
    # 记录开始时间
    start_time = time.time()
    print(f"[{threading.current_thread().name}] 主线程开始执行 - 时间: {start_time:.2f}")
    
    # 启动异步任务（不发送企业微信消息，只测试 HTTP 请求）
    task_thread = run_async_task(connect_make(
        data=result.success_response("测试消息"),
        webhook_url="https://httpbin.org/post",  # 使用 httpbin 进行测试
        user_id=None,  # 不发送企业微信消息
        agent_id=None,
        type=BusinessType.PRODUCTION
    ))
    
    # 立即执行其他操作，证明没有阻塞
    print(f"[{threading.current_thread().name}] 异步任务已启动，主线程继续执行其他操作...")
    
    for i in range(5):
        time.sleep(0.2)
        elapsed_time = time.time() - start_time
        print(f"[{threading.current_thread().name}] 主线程操作 {i+1} - 经过时间: {elapsed_time:.2f}s")
    
    # 等待异步任务完成
    task_thread.join(timeout=10)
    
    end_time = time.time()
    total_time = end_time - start_time
    print(f"[{threading.current_thread().name}] 测试完成 - 总时间: {total_time:.2f}s")
    
    if total_time < 2.0:
        print("✅ 异步执行成功！主线程没有被阻塞")
    else:
        print("❌ 可能存在阻塞问题")
    
    print("=== 异步测试结束 ===")

if __name__ == "__main__":
    test_async_execution()
