# Mock government portals

A simulated copy of the government sites our flow files with and tracks, served by the API under `/api/mockgov`. It has the same paths, the same form control names, a CAPTCHA and an OTP, so the flow and the screens behave as they will against a real portal. Everything on it is marked as a demo, and nothing goes to any government office.

Open `/api/mockgov/` (on the web build at `http://localhost:3001/api/mockgov/`) for a page of links.

## What is mocked

- **API Setu eDistrict UP v3**, at `/api/mockgov/apisetu.gov.in/edistrictup/v3`, built from the published OpenAPI file:
  - `POST /incer/certificate`, `/ctcer/certificate`, `/dmcer/certificate`, `/btcer/certificate`, `/dtcer/certificate`, `/dpicr/certificate`.
  - Headers `X-APISETU-CLIENTID` and `X-APISETU-APIKEY` (demo values `demo-client` and `demo-key`).
  - Body `{txnId, format: "pdf", certificateParameters: {ApplicationNo, CertificateID}, consentArtifact?}`.
  - Errors in the published shape `{error, errorDescription}`: 400 `missing_parameter`, `invalid_txnid`, `invalid_format`; 401 `invalid_authentication`; 404 `record_not_found`, `url_not_found`.
  - The demo record `DEMO-APP-1` and `DEMO-CERT-1` returns a sample PDF for every certificate type. An income certificate filed on the mock e-District returns its PDF once its timeline reaches "Certificate ready".
- **SSPY pensions**, at `/api/mockgov/sspy-up.gov.in/oap/public_new`:
  - `UserRegistrationForm.aspx?Scheme=OldAgePension|WidowPension|HandicapPension`: GET shows the form, POST files it. The control names are the real ones (`txt_name`, `txt_fathers_name`, `txt_dob`, `ddl_gender`, `ddl_Area`, `ddl_category`, `ddl_district`, `ddl_thesil`, `txt_mobile`, `ddl_bank`, `ddl_branch`, `txt_account_number`, `hidden_ifsc`, `txt_captcha`, and the others).
  - `Captcha.ashx?t=<token>`: the picture.
  - `ApplicationStatus.aspx`: status by registration number and CAPTCHA. `ApplicationStatus.ashx?regno=`: a JSON feed of the same timeline, only on the mock.
  - `UserUpdateMobileNo.aspx`: change the mobile with an OTP and a CAPTCHA (demo OTP `123456`).
- **e-District income certificate**, at `/api/mockgov/edistrict.up.gov.in/edistrict/Certificate`: `IncomeCertificateApplication.aspx` to file and `ApplicationStatus.aspx` to track. It shows the Certificate ID when ready, which is what the API Setu endpoint above asks for.
- **NFSA ration card tracking**, at `/api/mockgov/nfsa.up.gov.in/Food/TrackingRationCard/TrackApplication.aspx`: application number, mobile, CAPTCHA, then an OTP. Demo application `UPRC2026000001` with mobile `9876543210`.

The timeline moves one step every `PORTAL_MOCK_STEP_SECONDS` (45 by default): submitted, being checked, approved, then paid or issued.

## How the flow uses it

`PORTAL_MODE=mockgov` (the Docker Compose default) makes `portal/http.py` file applications by posting these forms. Before the form is sent, the portal shows its CAPTCHA picture. Sahayak sends it to the app as an `agent.speaking` event with `input: {captcha: true, image_url, length}`. The person types the letters, they are read by code and never reach the model, and a wrong answer brings a fresh picture. Sahayak never solves a CAPTCHA.

`PORTAL_MODE=mock` skips the forms and only simulates the timeline. In production the mock routes are off unless `MOCKGOV_ENABLED=true`.

Pointing the same code at a real portal changes only the base address and needs the department's written approval.
