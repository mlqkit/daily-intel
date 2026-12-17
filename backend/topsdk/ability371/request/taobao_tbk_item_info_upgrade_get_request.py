from typing import List
from topsdk.client import BaseRequest
from topsdk.util import convert_struct_list,convert_basic_list,convert_struct,convert_basic
from datetime import datetime


class TaobaoTbkItemInfoUpgradeGetRequest(BaseRequest):

    def __init__(
        self,
        item_id: str = None,
        ip: str = None,
        biz_scene_id: str = None,
        promotion_type: str = None,
        relation_id: str = None,
        manage_item_pub_id: int = None,
        get_tlj_info: int = None,
        uvid: str = None,
        special_id: str = None,
        device_value: str = None,
        device_encrypt: str = None,
        device_type: str = None,
        item_dto: list = None
    ):
        """
            商品ID。多个用","分割，一次最多查询20个
        """
        self._item_id = item_id
        """
            ip地址，影响邮费获取，如果不传或者传入不准确，邮费无法精准提供
        """
        self._ip = ip
        """
            1-动态ID转链场景，2-消费者比价场景，3-商品库导购场景（不填默认为1）；场景id使用说明参考《淘宝客新商品ID升级》白皮书：https://www.yuque.com/taobaolianmengguanfangxiaoer/zmig94/tfyt0pahmlpzu2ud
        """
        self._biz_scene_id = biz_scene_id
        """
            1-自购省，2-推广赚（代理模式专属ID，代理模式必填，非代理模式不用填写该字段）
        """
        self._promotion_type = promotion_type
        """
            渠道关系ID，仅适用于渠道推广场景
        """
        self._relation_id = relation_id
        """
            商品库服务账户(场景id3权限对应的memberid）
        """
        self._manage_item_pub_id = manage_item_pub_id
        """
            是否获取单品淘礼金剩余数量，0-否，1-是，默认否(仅开通淘礼金权限媒体可查)
        """
        self._get_tlj_info = get_tlj_info
        """
            加密用户标识
        """
        self._uvid = uvid
        """
            会员运营id
        """
        self._special_id = special_id
        """
            设备号加密后的值（MD5加密需32位小写）；请先签署协议https://pub.alimama.com/fourth/protocol/common.htm?key=hangye_laxin
        """
        self._device_value = device_value
        """
            设备号加密类型：MD5；请先签署协议https://pub.alimama.com/fourth/protocol/common.htm?key=hangye_laxin
        """
        self._device_encrypt = device_encrypt
        """
            设备号类型：IDFA或OAID；请先签署协议https://pub.alimama.com/fourth/protocol/common.htm?key=hangye_laxin
        """
        self._device_type = device_type
        """
            商品信息
        """
        self._item_dto = item_dto

    @property
    def item_id(self):
        return self._item_id

    @item_id.setter
    def item_id(self, item_id):
        if isinstance(item_id, str):
            self._item_id = item_id
        else:
            raise TypeError("item_id must be str")
    @property
    def ip(self):
        return self._ip

    @ip.setter
    def ip(self, ip):
        if isinstance(ip, str):
            self._ip = ip
        else:
            raise TypeError("ip must be str")
    @property
    def biz_scene_id(self):
        return self._biz_scene_id

    @biz_scene_id.setter
    def biz_scene_id(self, biz_scene_id):
        if isinstance(biz_scene_id, str):
            self._biz_scene_id = biz_scene_id
        else:
            raise TypeError("biz_scene_id must be str")
    @property
    def promotion_type(self):
        return self._promotion_type

    @promotion_type.setter
    def promotion_type(self, promotion_type):
        if isinstance(promotion_type, str):
            self._promotion_type = promotion_type
        else:
            raise TypeError("promotion_type must be str")
    @property
    def relation_id(self):
        return self._relation_id

    @relation_id.setter
    def relation_id(self, relation_id):
        if isinstance(relation_id, str):
            self._relation_id = relation_id
        else:
            raise TypeError("relation_id must be str")
    @property
    def manage_item_pub_id(self):
        return self._manage_item_pub_id

    @manage_item_pub_id.setter
    def manage_item_pub_id(self, manage_item_pub_id):
        if isinstance(manage_item_pub_id, int):
            self._manage_item_pub_id = manage_item_pub_id
        else:
            raise TypeError("manage_item_pub_id must be int")
    @property
    def get_tlj_info(self):
        return self._get_tlj_info

    @get_tlj_info.setter
    def get_tlj_info(self, get_tlj_info):
        if isinstance(get_tlj_info, int):
            self._get_tlj_info = get_tlj_info
        else:
            raise TypeError("get_tlj_info must be int")
    @property
    def uvid(self):
        return self._uvid

    @uvid.setter
    def uvid(self, uvid):
        if isinstance(uvid, str):
            self._uvid = uvid
        else:
            raise TypeError("uvid must be str")
    @property
    def special_id(self):
        return self._special_id

    @special_id.setter
    def special_id(self, special_id):
        if isinstance(special_id, str):
            self._special_id = special_id
        else:
            raise TypeError("special_id must be str")
    @property
    def device_value(self):
        return self._device_value

    @device_value.setter
    def device_value(self, device_value):
        if isinstance(device_value, str):
            self._device_value = device_value
        else:
            raise TypeError("device_value must be str")
    @property
    def device_encrypt(self):
        return self._device_encrypt

    @device_encrypt.setter
    def device_encrypt(self, device_encrypt):
        if isinstance(device_encrypt, str):
            self._device_encrypt = device_encrypt
        else:
            raise TypeError("device_encrypt must be str")
    @property
    def device_type(self):
        return self._device_type

    @device_type.setter
    def device_type(self, device_type):
        if isinstance(device_type, str):
            self._device_type = device_type
        else:
            raise TypeError("device_type must be str")
    @property
    def item_dto(self):
        return self._item_dto

    @item_dto.setter
    def item_dto(self, item_dto):
        if isinstance(item_dto, list):
            self._item_dto = item_dto
        else:
            raise TypeError("item_dto must be list")

    def get_api_name(self):
        return "taobao.tbk.item.info.upgrade.get"

    def to_dict(self):
        request_dict = {}
        if self._item_id is not None:
            request_dict["item_id"] = convert_basic(self._item_id)

        if self._ip is not None:
            request_dict["ip"] = convert_basic(self._ip)

        if self._biz_scene_id is not None:
            request_dict["biz_scene_id"] = convert_basic(self._biz_scene_id)

        if self._promotion_type is not None:
            request_dict["promotion_type"] = convert_basic(self._promotion_type)

        if self._relation_id is not None:
            request_dict["relation_id"] = convert_basic(self._relation_id)

        if self._manage_item_pub_id is not None:
            request_dict["manage_item_pub_id"] = convert_basic(self._manage_item_pub_id)

        if self._get_tlj_info is not None:
            request_dict["get_tlj_info"] = convert_basic(self._get_tlj_info)

        if self._uvid is not None:
            request_dict["uvid"] = convert_basic(self._uvid)

        if self._special_id is not None:
            request_dict["special_id"] = convert_basic(self._special_id)

        if self._device_value is not None:
            request_dict["device_value"] = convert_basic(self._device_value)

        if self._device_encrypt is not None:
            request_dict["device_encrypt"] = convert_basic(self._device_encrypt)

        if self._device_type is not None:
            request_dict["device_type"] = convert_basic(self._device_type)

        if self._item_dto is not None:
            request_dict["item_dto"] = convert_struct_list(self._item_dto)

        return request_dict

    def get_file_param_dict(self):
        file_param_dict = {}
        return file_param_dict

class TaobaoTbkItemInfoUpgradeGetItemDetailDTO:
    def __init__(
        self,
        trace_code: str = None,
        zg_bt_code: str = None,
        item_id: str = None
    ):
        """
            关联标识
        """
        self.trace_code = trace_code
        """
            自购补贴标识
        """
        self.zg_bt_code = zg_bt_code
        """
            商品ID
        """
        self.item_id = item_id

