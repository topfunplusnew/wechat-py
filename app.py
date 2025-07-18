# 内部企业微信账号 [生产业务] 自建应用

import os
from typing import Union
from dotenv import load_dotenv
from flask import Flask, request, abort, render_template, Response
from wechatpy.work.crypto import WeChatCrypto
from wechatpy.exceptions import InvalidSignatureException
from wechatpy.work.exceptions import InvalidCorpIdException
from wechatpy.work import parse_message, create_reply
from wechatpy.work.messages import TextMessage, ImageMessage, VoiceMessage

from utils.enums import BusinessType, WebhookAddress
import asyncio
import utils.res as result
from utils.make import connect_make
from utils.sqlite import get_db_instance
import logging
import threading
# 加载 .env 文件
load_dotenv()

app: Flask = Flask(__name__)
logger = logging.getLogger(__name__)


def run_async_task(coro):
    """在新线程中运行异步任务"""
    def run_in_thread():
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(coro)
            loop.close()
        except Exception as e:
            logger.error(f"异步任务执行失败: {str(e)}")

    thread = threading.Thread(target=run_in_thread, daemon=True)
    thread.start()
    return thread


@app.route("/")
def index() -> str:
    host: str = request.url_root
    return render_template("index.html", host=host)

# 生产部门应用


@app.route("/produce/wechat", methods=["GET", "POST"])
def wechat_produce() -> Union[str, Response]:
    signature: str = request.args.get("msg_signature", "")
    timestamp: str = request.args.get("timestamp", "")
    nonce: str = request.args.get("nonce", "")
    TOKEN: str = os.getenv("WECHAT_PRODUCE_TOKEN", "")
    EncodingAESKey: str = os.getenv("WECHAT_PRODUCE_ENCODING_AES_KEY", "")
    CorpId: str = os.getenv("WECHAT_PRODUCE_CORP_ID", "")

    crypto: WeChatCrypto = WeChatCrypto(TOKEN, EncodingAESKey, CorpId)
    if request.method == "GET":
        echo_str: str = request.args.get("echostr", "")
        try:
            echo_str = crypto.check_signature(
                signature, timestamp, nonce, echo_str)
        except InvalidSignatureException:
            abort(403)
        return echo_str
    else:
        try:
            decrypted_msg: str = crypto.decrypt_message(
                request.data, signature, timestamp, nonce)
        except (InvalidSignatureException, InvalidCorpIdException):
            abort(403)
        msg: Union[TextMessage, ImageMessage, VoiceMessage |
                   None] = parse_message(decrypted_msg)

        if msg is not None:
            # 获取用户发送的信息
            user_id: str = msg.source  # 发送者的用户ID
            agent_id: int = msg.agent  # 应用的AgentID

            if msg.type == "text":
                # 获取文本消息内容
                user_message: str = msg.content
                print(f"用户 {user_id} 发送了文本消息: {user_message}")

                # 获取数据库实例
                db = get_db_instance("data/app.db")

                # 检查用户是否在10分钟内已有处理中的任务
                processing_flag = db.select_one(
                    "user_sessions",
                    where="user_id = ? AND session_data LIKE '%processing%' AND datetime(created_at) > datetime('now', '-10 minutes')",
                    params=(user_id,)
                )

                if processing_flag:
                    # 如果10分钟内有处理中的任务，不发送立即回复
                    print(f"用户 {user_id} 在10分钟内有处理中的任务，跳过立即回复")
                    reply = ""
                else:
                    # 首次处理或超过10分钟间隔，发送回复并设置flag
                    reply = create_reply(
                        f"好的，请稍后。。。", msg, True)

                    # 清理旧的处理标志
                    db.execute_update(
                        "DELETE FROM user_sessions WHERE user_id = ? AND session_data LIKE '%processing%'",
                        (user_id,)
                    )

                    # 在数据库中设置新的处理标志
                    db.insert("user_sessions", {
                        "user_id": user_id,
                        "session_data": {"status": "processing", "module": "production", "message": user_message}
                    })

                # 调用工作流处理函数
                run_async_task(connect_make(data=result.success_response(
                    user_message), webhook_url=WebhookAddress.PRODUCTION.value,
                    user_id=user_id, agent_id=agent_id, type=BusinessType.PRODUCTION))
            elif msg.type == "image":
                # 获取图片消息
                media_id: str = msg.media_id
                print(f"用户 {user_id} 发送了图片，media_id: {media_id}")
                reply = create_reply("收到了你的图片", msg, True)

            elif msg.type == "voice":
                # 获取语音消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了语音，media_id: {media_id}")
                reply = create_reply("收到了你的语音", msg, True)

            elif msg.type == "file":
                # 获取文件消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了文件，media_id: {media_id}")
                reply = create_reply("收到了你的文件", msg, True)

            else:
                print(f"用户 {user_id} 发送了 {msg.type} 类型的消息")
                reply = create_reply(
                    "Can not handle this for now", msg, True)

            # 只有当reply不为空时才进行加密和返回
            if reply:
                res: str = crypto.encrypt_message(reply, nonce, timestamp)
                return res

        return "success"

# 财务部门应用


@app.route("/financial/wechat", methods=["GET", "POST"])
def wechat_financial() -> Union[str, Response]:
    signature: str = request.args.get("msg_signature", "")
    timestamp: str = request.args.get("timestamp", "")
    nonce: str = request.args.get("nonce", "")
    TOKEN: str = os.getenv("WECHAT_FINANCIAL_TOKEN", "")
    EncodingAESKey: str = os.getenv("WECHAT_FINANCIAL_ENCODING_AES_KEY", "")
    CorpId: str = os.getenv("WECHAT_FINANCIAL_CORP_ID", "")

    crypto: WeChatCrypto = WeChatCrypto(TOKEN, EncodingAESKey, CorpId)
    if request.method == "GET":
        echo_str: str = request.args.get("echostr", "")
        try:
            echo_str = crypto.check_signature(
                signature, timestamp, nonce, echo_str)
        except InvalidSignatureException:
            abort(403)
        return echo_str
    else:
        try:
            decrypted_msg: str = crypto.decrypt_message(
                request.data, signature, timestamp, nonce)
        except (InvalidSignatureException, InvalidCorpIdException):
            abort(403)
        msg: Union[TextMessage, ImageMessage, VoiceMessage |
                   None] = parse_message(decrypted_msg)

        if msg is not None:
            # 获取用户发送的信息
            user_id: str = msg.source  # 发送者的用户ID
            agent_id: int = msg.agent  # 应用的AgentID

            if msg.type == "text":
                # 获取文本消息内容
                user_message: str = msg.content
                print(f"用户 {user_id} 发送了文本消息: {user_message}")

                # 获取数据库实例
                db = get_db_instance("data/app.db")

                # 检查用户是否在10分钟内已有处理中的任务
                processing_flag = db.select_one(
                    "user_sessions",
                    where="user_id = ? AND session_data LIKE '%processing%' AND datetime(created_at) > datetime('now', '-10 minutes')",
                    params=(user_id,)
                )

                if processing_flag:
                    # 如果10分钟内有处理中的任务，不发送立即回复
                    print(f"用户 {user_id} 在10分钟内有处理中的任务，跳过立即回复")
                    reply = ""
                else:
                    # 首次处理或超过10分钟间隔，发送回复并设置flag
                    reply = create_reply(
                        f"好的，请稍后。。。", msg, True)

                    # 清理旧的处理标志
                    db.execute_update(
                        "DELETE FROM user_sessions WHERE user_id = ? AND session_data LIKE '%processing%'",
                        (user_id,)
                    )

                    # 在数据库中设置新的处理标志
                    db.insert("user_sessions", {
                        "user_id": user_id,
                        "session_data": {"status": "processing", "module": "financial", "message": user_message}
                    })

                # 调用工作流处理函数
                run_async_task(connect_make(data=result.success_response(
                    user_message), webhook_url=WebhookAddress.FINANCE.value,
                    user_id=user_id, agent_id=agent_id, type=BusinessType.FINANCE))

            elif msg.type == "image":
                # 获取图片消息
                media_id: str = msg.media_id
                print(f"用户 {user_id} 发送了图片，media_id: {media_id}")
                reply = create_reply("收到了你的图片", msg, True)

            elif msg.type == "voice":
                # 获取语音消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了语音，media_id: {media_id}")
                reply = create_reply("收到了你的语音", msg, True)

            elif msg.type == "file":
                # 获取文件消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了文件，media_id: {media_id}")
                reply = create_reply("收到了你的文件", msg, True)

            else:
                print(f"用户 {user_id} 发送了 {msg.type} 类型的消息")
                reply = create_reply(
                    "Can not handle this for now", msg, True)

            # 只有当reply不为空时才进行加密和返回
            if reply:
                res: str = crypto.encrypt_message(reply, nonce, timestamp)
                return res

        return "success"

# 采购部门应用


@app.route("/purchase/wechat", methods=["GET", "POST"])
def wechat_purchase() -> Union[str, Response]:
    signature: str = request.args.get("msg_signature", "")
    timestamp: str = request.args.get("timestamp", "")
    nonce: str = request.args.get("nonce", "")
    TOKEN: str = os.getenv("WECHAT_PURCHASE_TOKEN", "")
    EncodingAESKey: str = os.getenv("WECHAT_PURCHASE_ENCODING_AES_KEY", "")
    CorpId: str = os.getenv("WECHAT_PURCHASE_CORP_ID", "")

    crypto: WeChatCrypto = WeChatCrypto(TOKEN, EncodingAESKey, CorpId)
    if request.method == "GET":
        echo_str: str = request.args.get("echostr", "")
        try:
            echo_str = crypto.check_signature(
                signature, timestamp, nonce, echo_str)
        except InvalidSignatureException:
            abort(403)
        return echo_str
    else:
        try:
            decrypted_msg: str = crypto.decrypt_message(
                request.data, signature, timestamp, nonce)
        except (InvalidSignatureException, InvalidCorpIdException):
            abort(403)
        msg: Union[TextMessage, ImageMessage, VoiceMessage |
                   None] = parse_message(decrypted_msg)

        if msg is not None:
            # 获取用户发送的信息
            user_id: str = msg.source  # 发送者的用户ID
            agent_id: int = msg.agent  # 应用的AgentID

            if msg.type == "text":
                # 获取文本消息内容
                user_message: str = msg.content
                logger.info(f"用户 {user_id} 发送了文本消息: {user_message}")

                # 获取数据库实例
                db = get_db_instance("data/app.db")

                # 检查用户是否在10分钟内已有处理中的任务
                processing_flag = db.select_one(
                    "user_sessions",
                    where="user_id = ? AND session_data LIKE '%processing%' AND datetime(created_at) > datetime('now', '-10 minutes')",
                    params=(user_id,)
                )

                if processing_flag:
                    # 如果10分钟内有处理中的任务，不发送立即回复
                    logger.info(f"用户 {user_id} 在10分钟内有处理中的任务，跳过立即回复")
                    reply = ""
                else:
                    # 首次处理或超过10分钟间隔，发送回复并设置flag
                    reply = create_reply(
                        f"好的，请稍后。。。", msg, True)

                    # 清理旧的处理标志
                    db.execute_update(
                        "DELETE FROM user_sessions WHERE user_id = ? AND session_data LIKE '%processing%'",
                        (user_id,)
                    )

                    # 在数据库中设置新的处理标志
                    db.insert("user_sessions", {
                        "user_id": user_id,
                        "session_data": {"status": "processing", "module": "purchase", "message": user_message}
                    })

                # 调用工作流处理函数
                run_async_task(connect_make(data=result.success_response(
                    user_message), webhook_url=WebhookAddress.PURCHASING.value,
                    user_id=user_id, agent_id=agent_id, type=BusinessType.PURCHASING))

            elif msg.type == "image":
                # 获取图片消息
                media_id: str = msg.media_id
                logger.info(f"用户 {user_id} 发送了图片，media_id: {media_id}")
                reply = create_reply("收到了你的图片", msg, True)

            elif msg.type == "voice":
                # 获取语音消息
                media_id = msg.media_id
                logger.info(f"用户 {user_id} 发送了语音，media_id: {media_id}")
                reply = create_reply("收到了你的语音", msg, True)

            elif msg.type == "file":
                # 获取文件消息
                media_id = msg.media_id
                logger.info(f"用户 {user_id} 发送了文件，media_id: {media_id}")
                reply = create_reply("收到了你的文件", msg, True)

            else:
                logger.warning(f"用户 {user_id} 发送了 {msg.type} 类型的消息")
                reply = create_reply(
                    "Can not handle this for now", msg, True)

            # 只有当reply不为空时才进行加密和返回
            if reply:
                res: str = crypto.encrypt_message(reply, nonce, timestamp)
                return res

        return "success"


# 销售部门应用
@app.route("/sale/wechat", methods=["GET", "POST"])
def wechat_sale() -> Union[str, Response]:
    signature: str = request.args.get("msg_signature", "")
    timestamp: str = request.args.get("timestamp", "")
    nonce: str = request.args.get("nonce", "")
    TOKEN: str = os.getenv("WECHAT_SALE_TOKEN", "")
    EncodingAESKey: str = os.getenv("WECHAT_SALE_ENCODING_AES_KEY", "")
    CorpId: str = os.getenv("WECHAT_SALE_CORP_ID", "")

    crypto: WeChatCrypto = WeChatCrypto(TOKEN, EncodingAESKey, CorpId)
    if request.method == "GET":
        echo_str: str = request.args.get("echostr", "")
        try:
            echo_str = crypto.check_signature(
                signature, timestamp, nonce, echo_str)
        except InvalidSignatureException:
            abort(403)
        return echo_str
    else:
        try:
            decrypted_msg: str = crypto.decrypt_message(
                request.data, signature, timestamp, nonce)
        except (InvalidSignatureException, InvalidCorpIdException):
            abort(403)
        msg: Union[TextMessage, ImageMessage, VoiceMessage |
                   None] = parse_message(decrypted_msg)

        if msg is not None:
            # 获取用户发送的信息
            user_id: str = msg.source  # 发送者的用户ID
            agent_id: int = msg.agent  # 应用的AgentID

            if msg.type == "text":
                # 获取文本消息内容
                user_message: str = msg.content
                print(f"用户 {user_id} 发送了文本消息: {user_message}")

                # 获取数据库实例
                db = get_db_instance("data/app.db")

                # 检查用户是否在10分钟内已有处理中的任务
                processing_flag = db.select_one(
                    "user_sessions",
                    where="user_id = ? AND session_data LIKE '%processing%' AND datetime(created_at) > datetime('now', '-10 minutes')",
                    params=(user_id,)
                )

                if processing_flag:
                    # 如果10分钟内有处理中的任务，不发送立即回复
                    print(f"用户 {user_id} 在10分钟内有处理中的任务，跳过立即回复")
                    reply = ""
                else:
                    # 首次处理或超过10分钟间隔，发送回复并设置flag
                    reply = create_reply(
                        f"好的，请稍后。。。", msg, True)

                    # 清理旧的处理标志
                    db.execute_update(
                        "DELETE FROM user_sessions WHERE user_id = ? AND session_data LIKE '%processing%'",
                        (user_id,)
                    )

                    # 在数据库中设置新的处理标志
                    db.insert("user_sessions", {
                        "user_id": user_id,
                        "session_data": {"status": "processing", "module": "sales", "message": user_message}
                    })

                # 调用工作流处理函数
                run_async_task(connect_make(data=result.success_response(
                    user_message), webhook_url=WebhookAddress.SALES.value,
                    user_id=user_id, agent_id=agent_id, type=BusinessType.SALES))

            elif msg.type == "image":
                # 获取图片消息
                media_id: str = msg.media_id
                print(f"用户 {user_id} 发送了图片，media_id: {media_id}")
                reply = create_reply("收到了你的图片", msg, True)

            elif msg.type == "voice":
                # 获取语音消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了语音，media_id: {media_id}")
                reply = create_reply("收到了你的语音", msg, True)

            elif msg.type == "file":
                # 获取文件消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了文件，media_id: {media_id}")
                reply = create_reply("收到了你的文件", msg, True)

            else:
                print(f"用户 {user_id} 发送了 {msg.type} 类型的消息")
                reply = create_reply(
                    "Can not handle this for now", msg, True)

            # 只有当reply不为空时才进行加密和返回
            if reply:
                res: str = crypto.encrypt_message(reply, nonce, timestamp)
                return res

        return "success"


# 通用入口
@app.route("/enterprise", methods=["GET", "POST"])
def wechat_common() -> Union[str, Response]:
    # 获取微信请求的参数
    signature: str = request.args.get("msg_signature", "")
    timestamp: str = request.args.get("timestamp", "")
    nonce: str = request.args.get("nonce", "")

    # 获取.env中的配置
    TOKEN: str = os.getenv("WECHAT_COMMON_TOKEN", "")
    EncodingAESKey: str = os.getenv("WECHAT_COMMON_ENCODING_AES_KEY", "")
    CorpId: str = os.getenv("WECHAT_COMMON_CORP_ID", "")
    WebHookAddress: str = os.getenv("WEBHOOK_COMMON_ADDRESS", "")

    crypto: WeChatCrypto = WeChatCrypto(TOKEN, EncodingAESKey, CorpId)
    if request.method == "GET":
        echo_str: str = request.args.get("echostr", "")
        try:
            echo_str = crypto.check_signature(
                signature, timestamp, nonce, echo_str)
        except InvalidSignatureException:
            abort(403)
        return echo_str
    else:
        try:
            decrypted_msg: str = crypto.decrypt_message(
                request.data, signature, timestamp, nonce)
        except (InvalidSignatureException, InvalidCorpIdException):
            abort(403)
        msg: Union[TextMessage, ImageMessage, VoiceMessage |
                   None] = parse_message(decrypted_msg)

        if msg is not None:
            # 获取用户发送的信息
            user_id: str = msg.source  # 发送者的用户ID
            agent_id: int = msg.agent  # 应用的AgentID

            if msg.type == "text":
                # 获取文本消息内容
                user_message: str = msg.content
                print(f"用户 {user_id} 发送了文本消息: {user_message}")
                reply = create_reply(
                    f"好的，请稍后。。。", msg, True)
                # 这里可以调用工作流处理函数
                run_async_task(connect_make(data=result.success_response(
                    user_message), webhook_url=WebHookAddress,
                    user_id=user_id, agent_id=agent_id, type=BusinessType.SALES))

            elif msg.type == "image":
                # 获取图片消息
                media_id: str = msg.media_id
                print(f"用户 {user_id} 发送了图片，media_id: {media_id}")
                reply = create_reply("收到了你的图片", msg, True)
                run_async_task(connect_make(data=result.success_response(
                    media_id), webhook_url=WebHookAddress,
                    user_id=user_id, agent_id=agent_id, type=BusinessType.SALES))

            elif msg.type == "voice":
                # 获取语音消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了语音，media_id: {media_id}")
                reply = create_reply("收到了你的语音", msg, True)

            elif msg.type == "file":
                # 获取文件消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了文件，media_id: {media_id}")
                reply = create_reply("收到了你的文件", msg, True)

            else:
                print(f"用户 {user_id} 发送了 {msg.type} 类型的消息")
                reply = create_reply(
                    "Can not handle this for now", msg, True)

            res: str = crypto.encrypt_message(reply, nonce, timestamp)
            return res

        return "success"


if __name__ == "__main__":
    app.run("0.0.0.0", 11500, debug=True)
