# App showcase

[Back to the README](../README.md) · [Every screen](screens.md) · [Design system](design-system.md)

One application, start to finish, the way a person meets it. Kamla Devi, 64, lost her husband two years ago and gets no pension. She has never filled a form. Everything below is the real app running from the Docker stack with the demo account.

<p align="center">
<img src="media/tour.gif" alt="A tour of the app: language, welcome, log in, profile, applications" width="260">
</p>

## 1. She says who she is

The language screen asks by voice and by tap. Hindi or English, changed any time from the profile. Sign up is four spoken steps: name, email, password, confirm. Log in is two.

<p align="center">
<img src="screens/en-language.jpg" width="170"> <img src="screens/en-welcome.jpg" width="170"> <img src="screens/en-signup.jpg" width="170"> <img src="screens/en-login.jpg" width="170">
</p>

## 2. She talks, one thing at a time

"Pati guzar gaye, koi pension nahi milti." Sahayak asks age, income, family and land, one question at a time, and reads each answer back for a "haan". Every question is spoken, and the mic opens only when it is her turn. A box to type instead is always there. What she said is shown back as "You said", so she can see it was heard.

<p align="center">
<img src="screens/en-home.jpg" width="170"> <img src="screens/en-profile-details.jpg" width="170">
</p>

Any detail can be changed later from Your details. Sahayak asks that one question again.

## 3. Rules, not guesses, find her schemes

Fixed rules copied from official criteria decide eligibility. She qualifies for the widow pension: a woman, her husband has died, at least 18, family income within the limit, no other government pension. The result lists what she can get and says plainly why for each scheme she cannot.

<p align="center">
<img src="screens/en-schemes.jpg" width="170">
</p>

She can ask about the pension at any point, even in the middle of the form: how much, which papers, where to go, what happens after, whether she can take two pensions, what to do if someone asks for money. Sahayak answers from a written pack for that scheme, then goes back to the question it was asking.

## 4. She shows her papers

Before the form, Sahayak asks for the papers the portal wants: Aadhaar copy, bank passbook, age certificate, income certificate, her husband's death certificate, a photo and the no-other-pension affidavit. For each one she taps Take a photo or Choose a file, or says "camera", "file" or "sample". The name and numbers on a paper come from the paper, not from speech, and a mismatch is caught before anything is sent: "The paper shows a different name. Which is right?" The demo accepts any picture and reads it as her own paper, so a stakeholder can follow the whole path with a fake photo.

## 5. The form fills in front of her

Every field animates in with a tick as it is filled. On the typed form each question is read aloud, her answer is shown and read back, and it is saved only after a yes, by tap or by voice. Dates can be spoken as "15 March 1962".

<p align="center">
<img src="screens/en-application.jpg" width="170"> <img src="screens/en-applications.jpg" width="170">
</p>

Nothing is sent without "haan, bhej do". The consent line is spoken before the send button works.

## 6. The portal asks for a CAPTCHA, and she types it

Sahayak never solves a CAPTCHA. The portal's picture appears in the app, she types the letters, and they are read by code so they never reach the language model or a log. A wrong answer brings a new picture. In the demo the portal is the mock government site that ships with the repo, with the same page names, form control names and CAPTCHA as the real ones. See [mock-gov.md](mock-gov.md).

## 7. She gets a number and can follow it

The receipt is a ticket with her application number, read aloud on arrival, with copy, print and read again. The timeline moves from submitted to being checked, approved, then first payment.

<p align="center">
<img src="screens/en-application-detail.jpg" width="170"> <img src="screens/en-application-detail-end.jpg" width="170"> <img src="screens/en-receipt.jpg" width="170">
</p>

She can download the acknowledgement as a PDF in the language the app is set to, and a certificate once one exists. If the portal is down, a printable form lists what is filled in, what is missing, the papers to bring and where to get each one, with a signature box.

## 8. If it gets stuck, she complains

Money did not come? Pick what went wrong, add a note, and Sahayak writes a complaint letter with its own number, ready to copy or download as a PDF.

<p align="center">
<img src="screens/en-complaint.jpg" width="170"> <img src="screens/en-complaint-letter.jpg" width="170">
</p>

## 9. It remembers her, and forgets on request

With a Mem0 key, Sahayak remembers what she applied for and greets her with it next time. Saying "sab mita do" deletes her details, her applications and the memory, after a confirmation.

## In Hindi

Every screen above exists in Hindi. The first four:

<p align="center">
<img src="screens/hi-welcome.jpg" width="170"> <img src="screens/hi-home.jpg" width="170"> <img src="screens/hi-application.jpg" width="170"> <img src="screens/hi-receipt.jpg" width="170">
</p>

## The website

The pitch page at `/` and the invite page a relative opens from a shared link.

<p align="center">
<img src="screens/landing-desktop.jpg" width="640" alt="The landing page">
</p>

## Run it yourself

```bash
docker compose up --build
```

Open http://localhost:3000 and log in with `kamla@example.com` and `Gaon2026pension`. Add a Sarvam key for voice and a Groq or Gemini key for understanding. Without them the app still opens and says "key not set".
