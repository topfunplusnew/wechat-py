from enum import Enum

class BusinessType(Enum):
    PURCHASING = "采购"
    SALES = "销售"
    PRODUCTION = "生产"
    FINANCE = "财务"

class WebhookAddress(Enum):
    PURCHASING = "https://hook.us2.make.com/fm6eh0s19zqr9144d61g78ftfmt3gxmb"
    SALES = "https://hook.us2.make.com/srhrsbja6x8r41k0xsjkxbr895wqx8ee"
    PRODUCTION = "https://hook.us2.make.com/8nxu4m3pxwi9zzae7w5flerrimb8ouc9"
    FINANCE = "https://hook.us2.make.com/cn2f45t7kkr8eufyv4pwtg1gsk2sgp5y"