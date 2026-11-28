import json, os, urllib.request, time
SEARCH = "https://api.hankintailmoitukset.fi/avp/eformnotices/docs/search"
FIELDS = ("id,noticeNumber,datePublished,titleFi,cpvCodes,organisationNameFi,organisationNationalRegistrationNumber,"
          "includesFrameworkAgreement,includesDynamicPurcharingSystem,isPlan,mainType,type,procedureType,"
          "winnerOrganisations,descriptionFi,isCancelled")
def search(body):
    body = {"select": FIELDS, "top": 100, "count": True, **body}
    for i in range(4):
        try:
            req = urllib.request.Request(SEARCH, data=json.dumps(body).encode(), method="POST", headers={
                "Ocp-Apim-Subscription-Key": os.environ["HILMA_API_KEY"], "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            err = e; time.sleep(2*(i+1))
    raise err
