import os
import logging
from typing import Union
from datetime import datetime
from dotenv import load_dotenv

from flask import Flask, request, abort, render_template, Response
from wechatpy.work.crypto import WeChatCrypto
from wechatpy.exceptions import InvalidSignatureException
from wechatpy.work.exceptions import InvalidCorpIdException
from wechatpy.work import parse_message, create_reply
from wechatpy.work.messages import TextMessage, ImageMessage, VoiceMessage


from utils.enums import BusinessType,WebhookAddress
import asyncio
import utils.res as result
from utils.make import connect_make
# 加载 .env 文件
load_dotenv()

# 内部企业微信账号 [购买业务] 自建应用

TOKEN: str = os.getenv("WECHAT_PURCHASE_TOKEN", "7YYERZz3LzY3NHK38LKdsL")
EncodingAESKey: str = os.getenv(
    "WECHAT_PURCHASE_ENCODING_AES_KEY", "c2g1FIaV1OjstKtQstAbHjal3e2hsa89BJsKSKOLGIL")
CorpId: str = os.getenv("WECHAT_PURCHASE_CORP_ID", "ww7e95c37db626cb93")

app: Flask = Flask(__name__)


# 日志配置
def setup_logging():
    """配置日志记录"""
    # 创建 logs 目录
    logs_dir = os.path.join(os.path.dirname(__file__), 'logs')
    if not os.path.exists(logs_dir):
        os.makedirs(logs_dir)

    # 设置日志文件名（包含日期）
    log_filename = f"purchase_{datetime.now().strftime('%Y%m%d')}.log"
    log_filepath = os.path.join(logs_dir, log_filename)

    # 配置日志格式
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filepath, encoding='utf-8'),
            logging.StreamHandler()  # 同时输出到控制台
        ]
    )


# 初始化日志
setup_logging()
logger = logging.getLogger(__name__)


@app.route("/")
def index() -> str:
    host: str = request.url_root
    return render_template("index.html", host=host)


@app.route("/purchase/wechat", methods=["GET", "POST"])
async def wechat() -> Union[str, Response]:
    signature: str = request.args.get("msg_signature", "")
    timestamp: str = request.args.get("timestamp", "")
    nonce: str = request.args.get("nonce", "")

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
                reply: str = create_reply(
                    f"您发送的消息是: {user_message}, 采购工作流正在工作中，请您耐心等待。", msg).render()
                # 这里可以调用工作流处理函数
                asyncio.ensure_future(connect_make(data=result.success_response(
                    user_message), webhook_url=WebhookAddress.PURCHASING.value ,
                    user_id=user_id, agent_id=agent_id, type=BusinessType.PURCHASING))

            elif msg.type == "image":
                # 获取图片消息
                media_id: str = msg.media_id
                logger.info(f"用户 {user_id} 发送了图片，media_id: {media_id}")
                reply = create_reply("收到了你的图片", msg).render()

            elif msg.type == "voice":
                # 获取语音消息
                media_id = msg.media_id
                logger.info(f"用户 {user_id} 发送了语音，media_id: {media_id}")
                reply = create_reply("收到了你的语音", msg, False).render()

            elif msg.type == "file":
                # 获取文件消息
                media_id = msg.media_id
                logger.info(f"用户 {user_id} 发送了文件，media_id: {media_id}")
                reply = create_reply("收到了你的文件", msg).render()

            else:
                logger.warning(f"用户 {user_id} 发送了 {msg.type} 类型的消息")
                reply = create_reply(
                    "Can not handle this for now", msg).render()

            res: str = crypto.encrypt_message(reply, nonce, timestamp)
            return res

        return "success"


if __name__ == "__main__":
    logger.info("启动购买业务应用服务器...")
    app.run("127.0.0.1", 11500, debug=True)
