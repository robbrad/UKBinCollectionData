import ssl

import certifi
from requests.adapters import HTTPAdapter


class IntermediateCertificateAdapter(HTTPAdapter):
    """
    For a council whose server sends its own certificate but not the intermediate that
    signed it. Browsers cope by downloading the intermediate; `requests` does not, and
    fails with "unable to get local issuer certificate".

    Mount this on a session for that council's host only. It trusts the given intermediate
    (PEM text) as well as the normal certifi roots, and verification stays on. Keep the
    certificate as text in the scraper: the repo's .gitignore would drop a .pem data file
    from the package.
    """

    def __init__(self, intermediate_pem: str, **kwargs):
        # HTTPAdapter.__init__ calls init_poolmanager, so this has to be set first
        self._intermediate_pem = intermediate_pem
        super().__init__(**kwargs)

    def init_poolmanager(self, *args, **kwargs):
        context = ssl.create_default_context(cafile=certifi.where())
        context.load_verify_locations(cadata=self._intermediate_pem)
        kwargs["ssl_context"] = context
        return super().init_poolmanager(*args, **kwargs)
