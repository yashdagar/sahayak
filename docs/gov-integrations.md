# Government portals and APIs

Research report for the scheme adapters (issue 20 item 10). Everything here comes from public documentation and from reading the public pages and scripts of each portal with plain GET requests. No form was submitted, no OTP or CAPTCHA was touched, and no data endpoint was called. Checked 29 Nov 2026.

## Summary

- Only two official, documented APIs exist for our schemes: the API Setu **eDistrict Uttar Pradesh** certificate verification API and the DigiLocker issuer APIs. Both need an approved API Setu partner account.
- The old age pension, widow pension and ration card portals have **no API at all**. They are ASP.NET WebForms pages that post a form with a ViewState, a CAPTCHA and, for some steps, an OTP.
- myScheme has a JSON API behind its own website, but it is an internal API with no public documentation or terms for reuse.
- Approval to ask for: API Setu partner access (eDistrict certificate verification), written permission from the Social Welfare Department for SSPY, and from Food and Civil Supplies for the NFSA portal.

## 1. API Setu, eDistrict Uttar Pradesh (income certificate)

- Directory: https://apisetu.gov.in, spec: https://apisetu.gov.in/api_specification_v8/edistrictup.yaml (mirrored at https://api.apis.guru/v2/specs/apisetu.gov.in/edistrictup/3.0.0/openapi.json). Spec version 3.0.0, last changed 2021.
- Base URL: `https://apisetu.gov.in/edistrictup/v3`
- Auth: headers `X-APISETU-CLIENTID` and `X-APISETU-APIKEY`. Access is granted by the publisher after a subscription request (partners.apisetu.gov.in sign-up, then the SOP at https://apisetu.gov.in/sop). Terms: https://apisetu.gov.in/terms.php.
- Endpoints, all `POST`, JSON request, PDF response:
  - `/incer/certificate` income certificate
  - `/ctcer/certificate` caste certificate
  - `/dmcer/certificate` domicile certificate
  - `/btcer/certificate` birth certificate
  - `/dtcer/certificate` death certificate
  - `/dpicr/certificate` disabled person identity card
- Request body: `{"txnId": "<uuid>", "format": "pdf", "certificateParameters": {"ApplicationNo": "...", "CertificateID": "..."}, "consentArtifact": {...}}`.
- What it does: it **fetches an issued certificate** by application number and certificate id, with the citizen's consent artifact. It does not file a new application. There is no OTP or CAPTCHA in this API; consent replaces them.
- Use for us: the document check after the person has an income certificate (E-CHECK), and the "certificate first" plan step. Filing a new income certificate has no API.

## 2. DigiLocker and API Setu issuer and document APIs

- Documentation: https://docs.apisetu.gov.in. Document APIs return user documents with the person's consent through MeriPehchaan sign-in; service APIs return non-user data. Approval is by the publisher.
- Useful for us: pulling Aadhaar-linked documents the person already has in DigiLocker, without the person reading numbers aloud. Partner status is required.

## 3. SSPY, old age, widow and disability pension (sspy-up.gov.in)

- Stack: ASP.NET WebForms. No JSON API found, no Swagger, no documented API. `robots.txt` returns 404, so there are no stated crawl rules; there is no permission statement either.
- Public pages (GET):
  - `https://sspy-up.gov.in/oap/public_new/UserRegistrationForm.aspx?Scheme=OldAgePension` (also `WidowPension`, `HandicapPension`)
  - `https://sspy-up.gov.in/oap/public_new/UserUpdateMobileNo.aspx`
- Registration form (post back to the same page, with `__VIEWSTATE`, `__EVENTVALIDATION`, `__VIEWSTATEGENERATOR`):
  - `txt_name`, `txt_fathers_name`, `txt_dob`, `ddl_gender`, `ddl_Area`, `ddl_category`, `ddl_district`, `ddl_thesil`
  - `txt_mobile`, `txt_mobile_Confirm`
  - `ddl_bank`, `ddl_branch`, `txt_account_number`, `txt_confirm_account_no`, `hidden_ifsc`
  - `txt_income_application_no`, `txt_certification_by_tehsildaar` (the income certificate link)
  - `ddldoctype` (age proof type), `file_age` and `file_upload_photo` (uploads)
  - `txt_captcha` (a CAPTCHA image), `saveButton`
- Mobile update page: `ddl_schemetype`, `txtregno`, `txtaccount`, `mobno`, `otp`, `txtCaptcha`, `txtPassword`. An OTP and a CAPTCHA protect it.
- Status and pensioner list: third-party guides describe status by registration number and Aadhaar OTP steps for e-KYC. No endpoint was confirmed.
- Conclusion: there is no API to call. The only machine route is replaying the WebForms post: fetch the page, copy the hidden state fields, post the values and the CAPTCHA the person types. This works only with the department's written approval, and the CAPTCHA must be tapped by the person.

## 4. Ration card, UP Food and Civil Supplies (fcs.up.gov.in, nfsa.up.gov.in)

- Stack: ASP.NET WebForms. No API. `fcs.up.gov.in/robots.txt` returns 404. Application is through the eDistrict/eSathi citizen login or a CSC operator.
- Public pages (GET):
  - `https://nfsa.up.gov.in/Food/TrackingRationCard/TrackApplication.aspx`: fields `OTRNo`, `txtRC`, `mobileno`, `txtCaptcha`, `btnOTP`, `btnSearch`. Needs a CAPTCHA and an OTP.
  - `https://nfsa.up.gov.in/Food/Public_Form/RCSearchServices.aspx?Flag=RS` (also `HC`, `RD`, `RT`, `UD`, `UT`): ration card search by card or mobile, with `txtCaptcha` and `btnOTP`.
  - `https://nfsa.up.gov.in/Food/TrackingRationCard/NFSARCSearch.aspx`
- Login for filing: `https://eSathi.up.gov.in/citizenservices/login/login.aspx` and the eDistrict login (below).
- Conclusion: status checks sit behind an OTP to the registered mobile plus a CAPTCHA. Sahayak cannot and will not read the OTP; the person would type both. Needs the department's approval.

## 5. eDistrict UP and eSathi (filing certificates)

- `https://edistrict.up.gov.in/edistrictup` redirects to the portal. Its `robots.txt` request fails with an expired TLS certificate.
- Login pages: `https://edistrict.up.gov.in/edistrict/login/login.aspx`, `https://esathi.up.gov.in/citizenservices/login/login.aspx`. The home page offers DigiLocker sign-in.
- Filing an income certificate, caste or domicile certificate happens only inside the logged-in WebForms flow, with the citizen's or operator's login. No filing API is published. Only the API Setu verification APIs in section 1 are.

## 6. myScheme (myscheme.gov.in)

- Run by NeGD and Digital India Corporation. The FAQ says the site "redirects users to the respective scheme application page", so there is no filing.
- `robots.txt`: `Allow: /`, sitemap at `https://www.myscheme.gov.in/sitemap.xml`. No terms about reuse were found in the FAQ or About pages; the Terms page is client rendered and was not readable.
- Backend endpoints seen in the site's own scripts (not documented, not a public API):
  - `GET https://api.myscheme.gov.in/schemes/v6/public/schemes` (scheme data)
  - `https://api.myscheme.gov.in/transactions/v2/schemes/tracker` and `.../simpleList`
  - `https://api.myscheme.gov.in/accounts/v4/users/profile` and `.../user/bookmarks` (sign-in required)
  - `https://api.myscheme.gov.in/myscheme-crypto/v1/middleware`
  - Site routes `/api/apisetu/schemes` and `/api/apisetu/search`, which suggests an API Setu service API for myScheme exists.
- The site's scripts carry a shared `x-api-key` for the browser. It is the site's own key, not issued to us, so we do not use it.
- Next step: write to support-myscheme at digitalindia.gov.in and ask for API Setu access to the myScheme service API. Meanwhile scheme text stays hand-written in `schemes/packs` and `knowledge/`.

## What to ask for

- API Setu partner account: subscribe to eDistrict Uttar Pradesh (income certificate verification) and the DigiLocker document APIs.
- Social Welfare Department UP: written permission to submit SSPY registrations on a person's behalf, or an API.
- Food and Civil Supplies UP: the same for ration card status and filing.
- NeGD: myScheme service API access.

## Rules the adapters follow

- Off by default behind a feature flag. Tests use fakes only.
- CAPTCHA and OTP are always entered by the person. Sahayak never solves, bypasses or forwards them.
- No Aadhaar number is stored. Consent is recorded with the form hash.
- No call goes to any portal without the approval above.

## Other popular schemes (checked 30 Nov 2026)

The same finding as above holds for every scheme looked at: the official APIs only fetch a document that has already been issued, and none files an application.

- **API Setu** (181 publishers in the public listing). Every API found is a "certificate" pull with a consent, for example:
  - National Health Authority `pmjay/v3`: `POST /pmjay/certificate` (Ayushman Bharat e-card; DOB, FullName, UDF1, UDF2).
  - Department of Empowerment of Persons with Disabilities `swavlambancard/v3`: `POST /dpicr/certificate` (UDID; CERT_NO, FullName).
  - EPFO `epfindia/v3`: `/pecer/certificate` (pension payment order), `/uncrd/certificate` (UAN card), `/epfsc/certificate`.
  - Department of Pension and Pensioners Welfare `bhavishya/v3`: `POST /pecer/certificate`.
  - Other states' e-District, food and civil supplies, labour and transport departments follow the same shape. None is for UP pensions or the UP ration card.
  - Every request needs an approved partner account.
- **PM-KISAN** (`pmkisan.gov.in`): a public "Know your status" and beneficiary list page, no developer API. Integrated internally with PFMS, UIDAI and Income Tax; access would go through NIC or the ministry.
- **e-Shram** (`eshram.gov.in`): data is shared with states through a Data Sharing Portal and APIs, onboarded state by state. No public endpoint specification.
- **PM-JAY**: the Beneficiary Identification System is used by operators; only the e-card pull above is an outside API.
- **PMAY-G and PMAY-U**: web pages and reports only (AwaasSoft, `rhreporting.nic.in`, `pmay-urban.gov.in`), no API found.
- **National Scholarship Portal**: no public API documentation found.
- **myScheme**: an internal API only (see above); the site hands people over to each scheme's own portal to apply.
- **data.gov.in**: an open data platform with API access to many scheme datasets (for example NSAP beneficiary abstracts). It holds aggregate statistics, not individual applications or status.

Conclusion: no popular scheme offers a public API that files an application. Status and issued documents can be fetched where API Setu has a publisher and approval is given. Filing stays with the person, or goes through the portal's own form, which is what the mock portals imitate.
