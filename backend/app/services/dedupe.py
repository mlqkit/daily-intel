"""羊毛去重：跨源识别同一件商品的重复优惠。

指纹 = 归一化标题 + 价格。标题去掉促销词、店铺后缀、标点与空格，
让「【京东】XX 洗衣液 10kg」和「XX洗衣液10kg 京东自营」落到同一个指纹。
"""

import hashlib
import re

# 促销与来源噪声词，归一化时剔除，不参与指纹
NOISE = (
    "降价", "再降价", "新低价", "历史低价", "绝对值", "白菜价", "好价", "特价",
    "秒杀", "限时", "今日", "今日特价", "领券", "优惠券", "满减", "下单",
    "自营", "旗舰店", "官方", "京东", "天猫", "淘宝", "拼多多", "唯品会",
    "包邮", "到手价", "预告", "必买", "爆款", "新品", "plus会员", "plus",
)

# 标题里常见的品牌/促销符号，统一清掉
SYMBOLS = re.compile(r"[【】\[\]（）()《》<>\"'“”‘’·•\-—_,，。.、:：!！?？/\\|~～+*#@&%￥$]")
SPACES = re.compile(r"\s+")


def normalize_title(title: str) -> str:
    text = (title or "").lower()
    text = SYMBOLS.sub(" ", text)
    for word in NOISE:
        text = text.replace(word, " ")
    text = SPACES.sub("", text)
    return text


def fingerprint(title: str, price: float | None) -> str:
    base = normalize_title(title)
    # 价格取整到元，避免 99.9 与 99.90 被判成两件商品
    price_key = f"{round(price)}" if price is not None else ""
    raw = f"{base}|{price_key}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:40]


def is_duplicate_title(a: str, b: str) -> bool:
    """兜底近似判断：短标题被长标题完全包含也算重复。"""
    na, nb = normalize_title(a), normalize_title(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    short, long_ = (na, nb) if len(na) <= len(nb) else (nb, na)
    return len(short) >= 12 and short in long_
