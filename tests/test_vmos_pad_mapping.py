from vmos.cloud_api import _generate_signature
from vmos.pad_mapping import load_vmos_mapping


class FakeClient:
    def __init__(self, result=None, error=None):
        self.result, self.error = result, error

    def user_pad_list(self):
        if self.error:
            raise self.error
        return self.result


def test_mapping_from_user_pad_list():
    result = {
        "code": 200,
        "data": [
            {"padName": " GVvmos_001 ", "padCode": "ACP001"},
            {"padName": "", "padCode": "ACP002"},  # 没有名称，跳过
            {"padName": "GVvmos_003", "padCode": None},
        ],
    }
    assert load_vmos_mapping(FakeClient(result)) == {"GVvmos_001": "ACP001"}


def test_mapping_failure_returns_empty():
    assert load_vmos_mapping(FakeClient(error=RuntimeError("boom"))) == {}
    assert load_vmos_mapping(FakeClient({"code": 500, "msg": "x"})) == {}


def test_signature_format():
    headers = {"x-date": "20261213T010203Z", "Content-Type": "application/json", "x-host": "api.vmoscloud.com"}
    auth = _generate_signature("POST", "/p", headers, "{}", "AK", "SK")
    assert auth.startswith("HMAC-SHA256 Credential=AK, SignedHeaders=content-type;host;x-content-sha256;x-date, Signature=")
