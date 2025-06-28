# 内部企业微信账号 [生产业务] 自建应用

import os
from typing import Union
from dotenv import load_dotenv
from utils.enums import BusinessType
from flask import Flask, request, abort, render_template, Response
from wechatpy.work.crypto import WeChatCrypto
from wechatpy.exceptions import InvalidSignatureException
from wechatpy.work.exceptions import InvalidCorpIdException
from wechatpy.work import parse_message, create_reply
from wechatpy.work.messages import TextMessage, ImageMessage, VoiceMessage
from utils.api import _send_msg
import asyncio
# 加载 .env 文件
load_dotenv()

TOKEN: str = os.getenv("WECHAT_PRODUCE_TOKEN", "")
EncodingAESKey: str = os.getenv("WECHAT_PRODUCE_ENCODING_AES_KEY", "")
CorpId: str = os.getenv("WECHAT_PRODUCE_CORP_ID", "")

app: Flask = Flask(__name__)


@app.route("/")
def index() -> str:
    host: str = request.url_root
    return render_template("index.html", host=host)


@app.route("/produce/wechat", methods=["GET", "POST"])
async def wechat() -> Union[str, Response]:
    signature: str = request.args.get("msg_signature", "")
    timestamp: str = request.args.get("timestamp", "")
    nonce: str = request.args.get("nonce", "")

    crypto: WeChatCrypto = WeChatCrypto(TOKEN, EncodingAESKey, CorpId)
    if request.method == "GET":
        echo_str: str = request.args.get("echostr", "")
        try:
            echo_str = crypto.check_signature(signature, timestamp, nonce, echo_str)
        except InvalidSignatureException:
            abort(403)
        return echo_str
    else:
        try:
            decrypted_msg: str = crypto.decrypt_message(request.data, signature, timestamp, nonce)
        except (InvalidSignatureException, InvalidCorpIdException):
            abort(403)
        msg: Union[TextMessage, ImageMessage, VoiceMessage | None] = parse_message(decrypted_msg)

        if msg is not None:
            # 获取用户发送的信息
            user_id: str = msg.source  # 发送者的用户ID
            agent_id: int = msg.agent  # 应用的AgentID

            if msg.type == "text":
                # 获取文本消息内容
                user_message: str = msg.content
                print(f"用户 {user_id} 发送了文本消息: {user_message}")
                # 主动给用户发送消息 这个地方应该是提供一个http链接 当webhook受到消息时，调用这个链接
                # asyncio.ensure_future(_send_msg(user_id,agentid=agent_id,content="你好你好",type=BusinessType.PRODUCTION))
                reply: str = create_reply(f"你发送的消息是: {user_message}, 工作流正在工作中，请您耐心等待。", msg).render()

            elif msg.type == "image":
                # 获取图片消息
                media_id: str = msg.media_id
                print(f"用户 {user_id} 发送了图片，media_id: {media_id}")
                reply = create_reply("收到了你的图片", msg).render()

            elif msg.type == "voice":
                # 获取语音消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了语音，media_id: {media_id}")
                reply = create_reply("收到了你的语音", msg, False).render()

            elif msg.type == "file":
                # 获取文件消息
                media_id = msg.media_id
                print(f"用户 {user_id} 发送了文件，media_id: {media_id}")
                reply = create_reply("收到了你的文件", msg).render()

            else:
                print(f"用户 {user_id} 发送了 {msg.type} 类型的消息")
                reply = create_reply("Can not handle this for now", msg).render()

            res: str = crypto.encrypt_message(reply, nonce, timestamp)
            return res

        return "success"

# TODO 接收来自make的请求，向用户发送消息
"""
{
    "data": {
        "content": "你好你好"
    },
    "user_id": "USERID",
    "agent_id": 1000002
}
"""
@app.route("/back/accept", methods=["POST"])
def back_accept():
    if not request.is_json:
        return {"error": "Invalid content type, must be application/json"}, 400
    content = request.get_json()
    data = content.get("data")
    user_id = content.get("user_id")
    agent_id = content.get("agent_id")
    # 向用户发送消息
    asyncio.ensure_future(_send_msg(user_id,agentid=agent_id,content="你好你好",type=BusinessType.PRODUCTION))
    # 这里可以根据需要处理 code, message, data
    return {"status": "success", "received": {"code": 200, "message": "响应成功", "data": data}}, 200


if __name__ == "__main__":
    app.run("127.0.0.1", 11500, debug=True)
