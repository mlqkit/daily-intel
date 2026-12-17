from typing import List
from topsdk.client import BaseRequest
from topsdk.util import convert_struct_list,convert_basic_list,convert_struct,convert_basic
from datetime import datetime


class TaobaoTbkDgVegasTljListReportRequest(BaseRequest):

    def __init__(
        self,
        adzone_id: int = None,
        begin_date: int = None,
        end_date: int = None,
        page_no: int = None,
        page_size: int = None
    ):
        """
            推广位ID
        """
        self._adzone_id = adzone_id
        """
            礼金创建的起始时刻
        """
        self._begin_date = begin_date
        """
            礼金创建的最后时刻
        """
        self._end_date = end_date
        """
            页码
        """
        self._page_no = page_no
        """
            翻页不能超过10一页
        """
        self._page_size = page_size

    @property
    def adzone_id(self):
        return self._adzone_id

    @adzone_id.setter
    def adzone_id(self, adzone_id):
        if isinstance(adzone_id, int):
            self._adzone_id = adzone_id
        else:
            raise TypeError("adzone_id must be int")
    @property
    def begin_date(self):
        return self._begin_date

    @begin_date.setter
    def begin_date(self, begin_date):
        if isinstance(begin_date, int):
            self._begin_date = begin_date
        else:
            raise TypeError("begin_date must be int")
    @property
    def end_date(self):
        return self._end_date

    @end_date.setter
    def end_date(self, end_date):
        if isinstance(end_date, int):
            self._end_date = end_date
        else:
            raise TypeError("end_date must be int")
    @property
    def page_no(self):
        return self._page_no

    @page_no.setter
    def page_no(self, page_no):
        if isinstance(page_no, int):
            self._page_no = page_no
        else:
            raise TypeError("page_no must be int")
    @property
    def page_size(self):
        return self._page_size

    @page_size.setter
    def page_size(self, page_size):
        if isinstance(page_size, int):
            self._page_size = page_size
        else:
            raise TypeError("page_size must be int")

    def get_api_name(self):
        return "taobao.tbk.dg.vegas.tlj.list.report"

    def to_dict(self):
        request_dict = {}
        if self._adzone_id is not None:
            request_dict["adzone_id"] = convert_basic(self._adzone_id)

        if self._begin_date is not None:
            request_dict["begin_date"] = convert_basic(self._begin_date)

        if self._end_date is not None:
            request_dict["end_date"] = convert_basic(self._end_date)

        if self._page_no is not None:
            request_dict["page_no"] = convert_basic(self._page_no)

        if self._page_size is not None:
            request_dict["page_size"] = convert_basic(self._page_size)

        return request_dict

    def get_file_param_dict(self):
        file_param_dict = {}
        return file_param_dict

