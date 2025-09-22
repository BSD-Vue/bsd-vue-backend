import html
import zeep
from lxml import etree
from xmljson import badgerfish, XMLData
from collections import OrderedDict
import logging
logging.getLogger('zeep').setLevel(logging.ERROR)

class UnescapingPlugin(zeep.Plugin):
    def egress(self, envelope, http_headers, operation, binding_options):
        xml_string = etree.tostring(envelope).decode()
        xml_string = xml_string.replace('&amp;', '&')
        new_envelope = etree.fromstring(xml_string)
        return new_envelope, http_headers


class StudentVue:
    def __init__(self, username: str, password: str, xmljson_serializer: XMLData = badgerfish):
        self._username = username
        self._password = password

        self.xmljson_serializer = xmljson_serializer
        self.client = zeep.Client(
            'https://wa-bsd405-psv.edupoint.com/Service/PXPCommunication.asmx?WSDL',
            plugins=[UnescapingPlugin()]
        )

    def get_gradebook(self, report_period=None) -> OrderedDict:
        params = {}

        if report_period is not None:
            params['ReportPeriod'] = report_period

        return self._xml_json_serialize(self._make_service_request('Gradebook', **params))

    def _make_service_request(self, method_name, **kwargs) -> str:
        param_str = '&lt;Parms&gt;'
        for key, value in kwargs.items():
            param_str += '&lt;' + key + '&gt;'
            param_str += str(value)
            param_str += '&lt;/' + key + '&gt;'
        param_str += '&lt;/Parms&gt;'

        return self.client.service.ProcessWebServiceRequest(
            userID=self._username,
            password=self._password,
            skipLoginLog=1,
            parent=0,
            webServiceHandleName='PXPWebServices',
            methodName=method_name,
            paramStr=param_str
        )

    def _xml_json_serialize(self, xml_string: str) -> OrderedDict:
        return self.xmljson_serializer.data(etree.fromstring(xml_string))
