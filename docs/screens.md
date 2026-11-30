# Screens

[Back to the README](../README.md) · [App showcase](showcase.md) · [Design system](design-system.md)

Every screen of the app at phone width (390 x 844), captured from the running Docker stack with the demo account. English first, Hindi below.

## Start

| | | | |
|---|---|---|---|
| ![Language](screens/en-language.jpg) | ![Welcome](screens/en-welcome.jpg) | ![Sign up](screens/en-signup.jpg) | ![Log in](screens/en-login.jpg) |
| **Language**: say or tap Hindi or English | **Welcome**: the promise and one big mic | **Sign up**: four voice steps | **Log in**: speak the email, then the password |

![Forgot password](screens/en-forgot-password.jpg)

**Forgot password** is shown only when the server can send email.

## Talk

| | | |
|---|---|---|
| ![Home](screens/en-home.jpg) | ![Schemes](screens/en-schemes.jpg) | ![Your details](screens/en-profile-details.jpg) |
| **Home**: the conversation. The mic is closed while Sahayak speaks and opens when it is your turn. A type-it-instead box is always there. | **Schemes for you**: what the fixed eligibility rules found | **Your details**: tap any detail to change it and Sahayak asks again |

## Apply

| | | |
|---|---|---|
| ![Application](screens/en-application.jpg) | ![My applications](screens/en-applications.jpg) |
| **Your application**: every field fills in with a tick, then a spoken consent | **My applications**: filled-in and submitted, with the reference |

## Track and complain

| | | | |
|---|---|---|---|
| ![Application submitted](screens/en-application-detail.jpg) | ![Application submitted, lower half](screens/en-application-detail-end.jpg) | ![Complaint](screens/en-complaint.jpg) | ![Complaint letter](screens/en-complaint-letter.jpg) |
| **Application submitted**: the number, hear it again, copy it, print or save, and where it stands as a timeline | **Next steps**: download the acknowledgement, write a complaint, open the official portal, see what was sent | **Complaint**: pick what went wrong and add a note | **Letter**: a ready complaint letter with its own number, to copy or download |

The same four screens in Hindi:

| | | | |
|---|---|---|---|
| ![Application submitted](screens/hi-application-detail.jpg) | ![Next steps](screens/hi-application-detail-end.jpg) | ![Complaint](screens/hi-complaint.jpg) | ![Letter](screens/hi-complaint-letter.jpg) |

## You

![Profile](screens/en-profile.jpg)

**Profile**: language switch, your details, applications, a new conversation, log out.

## Hindi

| | | | |
|---|---|---|---|
| ![Welcome](screens/hi-welcome.jpg) | ![Log in](screens/hi-login.jpg) | ![Profile](screens/hi-profile.jpg) | ![Applications](screens/hi-applications.jpg) |

More Hindi captures: [language](screens/hi-language.jpg), [sign up](screens/hi-signup.jpg), [forgot password](screens/hi-forgot-password.jpg), [home](screens/hi-home.jpg), [schemes](screens/hi-schemes.jpg), [details](screens/hi-profile-details.jpg), [application](screens/hi-application.jpg), [receipt](screens/hi-receipt.jpg).

## Website

The landing page at `/` and the invite page at `/invite/`. The app lives at `/app/`.

| | |
|---|---|
| ![Landing page](screens/landing-desktop.jpg) | ![Landing page in Hindi](screens/landing-desktop-hi.jpg) |
| **Landing page**: the pitch, how it works, trust, schemes | **Landing page in Hindi**: one tap on the language button |

| | |
|---|---|
| ![Landing page on a phone](screens/landing-mobile.jpg) | ![Invite page](screens/invite.jpg) |
| **On a phone**: the same page, one column | **Invite page**: what a relative opens from a shared link |

## Try it

Live: https://sahayak-voice.netlify.app. Locally: `docker compose up --build`, then http://localhost:3000 for the landing page and http://localhost:3000/app/ for the app. Demo accounts are in the [README](../README.md#run-it-locally).
