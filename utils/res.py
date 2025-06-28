import json
import logging
import os
from datetime import datetime
from typing import Any, Dict

# 日志配置


def setup_logging():
    """配置日志记录"""
    logs_dir = os.path.join(os.path.dirname(__file__), '..', 'logs')
    if not os.path.exists(logs_dir):
        os.makedirs(logs_dir)

    log_filename = f"res_{datetime.now().strftime('%Y%m%d')}.log"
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


def build_response(status_code: int, message: str, data: Any = None) -> Dict[str, Any]:
    """
    构建标准的响应体

    Args:
        status_code (int): 状态码
        message (str): 状态消息
        data (Any): 响应数据，可选

    Returns:
        dict: 标准格式的响应体
    """
    logger.debug(f"构建响应体 - 状态码: {status_code}, 消息: {message}")

    response = {
        "status_code": status_code,
        "message": message,
        "data": data
    }
    return response


def success_response(message: str = "操作成功", data: Any = None) -> Dict[str, Any]:
    """
    构建成功响应

    Args:
        message (str): 成功消息
        data (Any): 响应数据

    Returns:
        dict: 成功响应体
    """
    logger.info(f"构建成功响应: {message}")
    return build_response(200, message, data)


def error_response(status_code: int, message: str, data: Any = None) -> Dict[str, Any]:
    """
    构建错误响应

    Args:
        status_code (int): 错误状态码
        message (str): 错误消息
        data (Any): 错误相关数据

    Returns:
        dict: 错误响应体
    """
    logger.warning(f"构建错误响应 - 状态码: {status_code}, 消息: {message}")
    return build_response(status_code, message, data)


def not_found_response(message: str = "资源未找到") -> Dict[str, Any]:
    """
    构建404响应

    Args:
        message (str): 错误消息

    Returns:
        dict: 404响应体
    """
    logger.warning(f"构建404响应: {message}")
    return build_response(404, message)


def server_error_response(message: str = "服务器内部错误") -> Dict[str, Any]:
    """
    构建500响应

    Args:
        message (str): 错误消息

    Returns:
        dict: 500响应体
    """
    logger.error(f"构建500响应: {message}")
    return build_response(500, message)


def to_json_string(response: Dict[str, Any], indent: int = 0) -> str:
    """
    将响应体转换为JSON字符串

    Args:
        response (dict): 响应体字典
        indent (int): JSON缩进，可选

    Returns:
        str: JSON字符串
    """
    logger.debug("将响应体转换为JSON字符串")
    try:
        json_str = json.dumps(response, ensure_ascii=False, indent=indent)
        logger.debug("JSON转换成功")
        return json_str
    except Exception as e:
        logger.error(f"JSON转换失败: {str(e)}")
        raise
