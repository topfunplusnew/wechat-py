import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from typing import Optional, Dict, Any, Union
from dotenv import load_dotenv
from utils.enums import BusinessType
import os

load_dotenv() 
class RequestClient:

    def __init__(
        self,
        max_retries: int = 3,
        backoff_factor: float = 0.3,
        timeout: float = 10.0,
        default_headers: Optional[Dict[str, str]] = None
    ):
        self.session = requests.Session()
        self.timeout = timeout
        self.default_headers = default_headers or {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }

        # 配置重试策略
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=backoff_factor,
            status_forcelist=[408, 429, 500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def request(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Union[Dict[str, Any], str, bytes]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        **kwargs
    ) -> requests.Response:
        headers = {**self.default_headers, **(headers or {})}
        timeout = timeout or self.timeout
        try:
            response = self.session.request(
                method=method.upper(),
                url=url,
                params=params,
                data=data,
                json=json_data,
                headers=headers,
                timeout=timeout,
                **kwargs
            )
            response.raise_for_status()  # 检查HTTP错误状态
            return response
        except requests.exceptions.RequestException as e:
            raise RequestException(f"Request failed: {str(e)}", original_exception=e)
    def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        **kwargs
    ) -> requests.Response:
        return self.request('GET', url, params=params, headers=headers, timeout=timeout, **kwargs)
    def post(
        self,
        url: str,
        data: Optional[Union[Dict[str, Any], str, bytes]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        **kwargs
    ) -> requests.Response:
        return self.request('POST', url, data=data, json_data=json_data, headers=headers, timeout=timeout, **kwargs)
    def put(
        self,
        url: str,
        data: Optional[Union[Dict[str, Any], str, bytes]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        **kwargs
    ) -> requests.Response:
        return self.request('PUT', url, data=data, json_data=json_data, headers=headers, timeout=timeout, **kwargs)

    def delete(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        **kwargs
    ) -> requests.Response:
        """发送DELETE请求"""
        return self.request('DELETE', url, headers=headers, timeout=timeout, **kwargs)
    def get_json(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        **kwargs
    ) -> Any:
        response = self.get(url, params=params, headers=headers, timeout=timeout, **kwargs)
        return response.json()
    def post_json(
        self,
        url: str,
        json_data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        **kwargs
    ) -> Any:
        response = self.post(url, json_data=json_data, headers=headers, timeout=timeout, **kwargs)
        return response.json()

class RequestException(Exception):
    """自定义请求异常类"""
    def __init__(self, message: str, original_exception: Optional[Exception] = None):
        super().__init__(message)
        self.original_exception = original_exception



# 获取应用access_token 用于自建应用调用一些API
# 创建客户端实例 os.getenv("WECHAT_PURCHASE_CORP_ID")  'corpsecret':os.getenv("PRODUCE_SECRECT")
client = RequestClient(max_retries=3, timeout=15)

def _get_access_token(corpid,corpsecret)->str:
    try:
        response = client.get('https://qyapi.weixin.qq.com/cgi-bin/gettoken', 
                            params={'corpid':corpid
                                    ,'corpsecret':corpsecret})
        code = response.status_code
        if code == 200:
            return response.json()
    except RequestException as e:
        print(f"请求失败: {e}")
        

# 获取通讯录access_token 用于获取本企业的人员信息
def _get_contact_access_token(corpid,corpsecret)->str:
    try:
        response = client.get('https://qyapi.weixin.qq.com/cgi-bin/gettoken', 
                            params={'corpid': corpid,'corpsecret':corpsecret})
        code = response.status_code
        if code == 200:
            return response.json()
    except RequestException as e:
        print(f"请求失败: {e}")

# 发送消息给某个用户
async def _send_msg(username,agentid,content,type:BusinessType) -> Optional[Dict[str, Any]]:
    corpid = os.getenv("WECHAT_PURCHASE_CORP_ID", "")
    corpsecret = None
    if BusinessType.PURCHASING == type:
        corpsecret = os.getenv("PURCHASE_SECRECT", "")
    if BusinessType.SALES == type:
        corpsecret = os.getenv("SALE_SECRECT", "")
    if BusinessType.PRODUCTION == type:
        corpsecret = os.getenv("PRODUCE_SECRECT", "")
    if BusinessType.FINANCE == type:
        corpsecret = os.getenv("FINANCIAL_SECRECT", "")
    try:
        response = _get_access_token(corpid=corpid, corpsecret=corpsecret)
        print(f"获取access_token: {response}")
        if not response or 'access_token' not in response:
            print("获取access_token失败")
            return None
        token = response.get('access_token')
        json_data = {
            "touser" : username,
            "toparty" : "",
            "totag" : "",
            "msgtype" : "text",
            "agentid" : agentid,
            "text" : {
                "content" : content
            },
            "safe":0,
            "enable_id_trans": 0,
            "enable_duplicate_check": 0,
            "duplicate_check_interval": 1800
            }
        response = client.post('https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token='+token, json_data=json_data)
        code = response.status_code
        if code == 200:
            print(f"消息发送成功: {response.json()}")
            return response.json()
    except RequestException as e:
        print(f"请求失败: {e}")