"""福利采集适配器注册表。"""

from .pdd import adapter as pdd_adapter
from .taobao import adapter as taobao_adapter
from .zhizhizhi import adapter as zhizhizhi_adapter

ADAPTERS = {
    a.key: a for a in (zhizhizhi_adapter, taobao_adapter, pdd_adapter)
}

SOURCE_LABELS = {key: a.label for key, a in ADAPTERS.items()}
