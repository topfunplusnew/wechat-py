import requests
import logging
import os
from datetime import datetime
from utils.enums import BusinessType
import utils.res as result
from utils.api import _send_msg
import asyncio
import concurrent.futures
# 日志配置


def setup_logging():
    """配置日志记录"""
    logs_dir = os.path.join(os.path.dirname(__file__), '..', 'logs')
    if not os.path.exists(logs_dir):
        os.makedirs(logs_dir)

    log_filename = f"make_{datetime.now().strftime('%Y%m%d')}.log"
    log_filepath = os.path.join(logs_dir, log_filename)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filepath, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )


setup_logging()
logger = logging.getLogger(__name__)

# 默认的 Make.com webhook 地址
DEFAULT_WEBHOOK_URL = "https://hook.us2.make.com/fm6eh0s19zqr9144d61g78ftfmt3gxmb"
DEFAULT_MESSAGE = "您好，这是示例数据，来自于服务器"


async def connect_make(data=None, webhook_url=None, user_id=None, agent_id=None, type=BusinessType.PRODUCTION):
    # 使用默认 webhook URL 如果没有提供
    if webhook_url is None:
        webhook_url = DEFAULT_WEBHOOK_URL
        logger.info("使用默认 webhook URL")
    else:
        logger.info(f"使用自定义 webhook URL: {webhook_url}")

    # 默认数据示例
    if data is None:
        data = result.success_response(data={
            "message": DEFAULT_MESSAGE,
            "timestamp": "2023-10-01T12:00:00Z"
        })
        logger.info("使用默认数据发送请求")
    else:
        logger.info("使用自定义数据发送请求")

    logger.info(f"准备向 Make.com 发送 POST 请求到: {webhook_url}")

    # 定义同步函数来执行 HTTP 请求
    def _make_request():
        try:
            # 发送 POST 请求
            response = requests.post(
                webhook_url,
                json=data,
                headers={
                    "Content-Type": "application/json"
                },
                timeout=30
            )
            # 检查响应状态
            response.raise_for_status()

            logger.info(f"请求成功，状态码: {response.status_code}")
            logger.debug(f"响应内容: {response.text}")
            
            return {
                "success": True,
                "status_code": response.status_code,
                "response_data": response.text
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"请求失败: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"错误状态码: {e.response.status_code}")

            return {
                "success": False,
                "error": str(e),
                "status_code": getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            }

    try:
        # 在线程池中异步执行 HTTP 请求
        loop = asyncio.get_event_loop()
        with concurrent.futures.ThreadPoolExecutor() as executor:
            result_data = await loop.run_in_executor(executor, _make_request)
            
            # 异步发送响应消息给用户
            if result_data["success"] and user_id and agent_id:
                # 在线程池中执行发送消息的操作
                def _send_response():
                    try:
                        _send_msg(user_id, agentid=agent_id, content=result_data["response_data"], type=type)
                    except Exception as e:
                        logger.error(f"发送响应消息失败: {str(e)}")
                
                await loop.run_in_executor(executor, _send_response)
        
        return result_data
        
    except Exception as e:
        logger.error(f"异步执行失败: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


# asyncio.ensure_future(connect_make())
