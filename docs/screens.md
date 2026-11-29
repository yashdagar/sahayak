# Screens

[Back to the README](../README.md) · [Design system](design-system.md)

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
| ![Application](screens/en-application.jpg) | ![Receipt](screens/en-application-detail.jpg) | ![My applications](screens/en-applications.jpg) |
| **Your application**: every field fills in with a tick, then a spoken consent | **Receipt**: application number, hear it again, copy it, print or save, open the official portal | **My applications**: filled-in and submitted, with the reference |

## You

![Profile](screens/en-profile.jpg)

**Profile**: language switch, your details, applications, a new conversation, log out.

## Hindi

| | | | |
|---|---|---|---|
| ![Welcome](screens/hi-welcome.jpg) | ![Log in](screens/hi-login.jpg) | ![Profile](screens/hi-profile.jpg) | ![Applications](screens/hi-applications.jpg) |

More Hindi captures: [language](screens/hi-language.jpg), [sign up](screens/hi-signup.jpg), [forgot password](screens/hi-forgot-password.jpg), [home](screens/hi-home.jpg), [schemes](screens/hi-schemes.jpg), [details](screens/hi-profile-details.jpg), [application](screens/hi-application.jpg), [receipt](screens/hi-receipt.jpg).

## Try it

Live: https://sahayak-voice.netlify.app. Locally: `docker compose up --build`, then http://localhost:3000. Demo accounts are in the [README](../README.md#run-it-locally).
