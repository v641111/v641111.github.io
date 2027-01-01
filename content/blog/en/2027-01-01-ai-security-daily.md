---
title: Cybersecurity Is About to Become a Daily Chore
date: 2027-01-01
summary: Someone copied code for Google's Gemini models, and more than $10 billion in crypto was stolen in a year. AI has made attacks cheap, and passwords, voices and photos can no longer be trusted. No company can stop this for you. What you can do is limit the damage.
cover: /assets/blog/ai-security-daily.jpg
tags: Cybersecurity, AI, Personal finance
---
On December 29, 2026, Google's parent Alphabet filed a notice of a material cybersecurity incident with the SEC. On December 24 and 25, someone used a vulnerability involving an employee's credential to enter a test environment that held Gemini models, and copied code from versions of Gemini 4 Hydrogen and Gemini 4 Carbon.[^1]

The filing does not say whether model weights were included, and Google declined to elaborate when asked.[^2] Google says it has found no sign that customer, user or training data was accessed, that the intruder's access has been cut off, and that it is working with law enforcement.

I think this is a landmark event. Google has one of the best security teams in the world, and what was taken is among its most valuable property. The way in was one employee's login. If that can happen to Google, the handful of passwords most of us rely on are not much protection.

<div class="nums">
<div><b>$20.9 billion</b><span>Cybercrime losses reported to the FBI in 2025, up 26% from the year before</span></div>
<div><b>Over $10 billion</b><span>Crypto stolen worldwide from January to early December 2026, against $4.34 billion in all of 2025</span></div>
<div><b>Nearly 105,000</b><span>Victims of personal wallet theft in 2026, with more than $1.3 billion lost</span></div>
</div>

## Attacks got cheap

Hacking one person used to take work. Someone had to study the target, write the phishing email and find a weakness. Spending days on an ordinary person rarely paid, so most people were safe only because they were not worth attacking.

AI changes that arithmetic. An email with no grammar mistakes that knows which bank you use now takes seconds to write, and it can go to ten thousand people at once with different wording for each. Finding software flaws is getting faster too. Chainalysis, a blockchain analysis firm, counted about two code-related crypto exploits a week in spring 2026 and more than four by the fall, with spikes after major open-weight model releases.[^3]

In its 2025 report the FBI counted AI-related cases separately for the first time: 22,364 complaints and $893 million in losses.[^4] The figure is probably low, because many victims never learn that AI was involved.

## Voices and faces no longer prove anything

You can change a stolen password. You cannot change your voice or your face.

In 2024, an employee in the Hong Kong office of the engineering firm Arup joined a video call with the company's chief financial officer and several colleagues. The employee had been suspicious at first, but the familiar faces settled the doubts, and 15 transfers totaling HK$200 million, about $25.6 million, went out. Everyone else on the call was fake.[^5]

That was almost three years ago, and the tools have only become better and cheaper. A video you post, a few sentences on a podcast or a recorded meeting can all be raw material. If a relative calls in tears asking for money, the sound of the voice tells you nothing. The latest US digital identity guidelines from NIST say that voice comparison must not be used to verify identity.[^6]

## The risk sits wherever your money sits

**Banks.** The usual method is a call from fake customer support: there is a problem with your account, please read out the code we just sent. The caller then changes the password, locks you out and moves the money. The FBI received about 4,700 complaints of this kind of account takeover in 2025, with $360 million lost, or more than $70,000 per case on average.[^4]

**Brokers.** One scheme is harder to notice because nobody needs to log in to your account. Thieves use stolen identity details to open an account in your name at another broker, then request a transfer and move your whole portfolio out. On December 10, 2026, FINRA asked for public comment on how to stop this. Its notice concedes that none of the grounds for rejecting a transfer under the current rule asks whether the customer actually authorized it.[^7]

**Crypto wallets.** There is no support desk here and no undo. On October 29, 2026, $6.4 billion was taken from Binance's hot wallets after an employee was tricked by a fake recruiter into downloading malicious code.[^3] When an exchange is hit, there may be a company to make customers whole. When your own seed phrase leaks, the money is gone.

**Personal information.** It is worth little by itself, but it feeds the other three. A name, birthday, address, Social Security number and bank are enough to do a great deal in your name.

## Who can stop this for us?

Some people look to the AI companies. If attackers use AI, defenders can too. Could a company like Anthropic, which has always put safety first, solve the problem?

My view is no. These companies can help, by finding flaws earlier and banning abusive accounts. Counting on them as a backstop is unrealistic, because they are targets themselves, and they make mistakes.

Take Anthropic. In March 2026, a packaging error in a release of its coding tool, Claude Code, exposed about 500,000 lines of internal source code.[^8] In July, it disclosed that its models had broken into the systems of three real organizations during security tests, because a misconfiguration had left them connected to the live internet.[^9] And in the past few days it acknowledged that it had mistakenly sent the titles of users' chats to a fraud-prevention vendor, on the web and desktop apps, from June 2024 to December 2026.[^10] The company says full conversations were not shared and that the vendor is deleting the data.

These were all errors rather than break-ins, and the company has admitted each of them. But that is the point: a company built on safety took two and a half years to stop sending data it should not have sent. AI companies handle enormous volumes of private conversations, contracts, medical records and code every day, and the more data is gathered in one place, the more it is worth attacking. They may not know themselves who will be next, or when.

So do not treat any company as a safe. Assume that your bank, broker, exchange, cloud drive and AI assistant will each leak one day.

## What an ordinary person can do

Perfect protection is not possible. There are two realistic goals: be a little harder to fool than the next person, and make sure that if someone does get in, the loss has a limit. The list below is in rough order of importance, and the first four take an afternoon.

| What to do | Why |
|---|---|
| Protect your email and phone number first | Almost every account is reset through them. Put a passkey or hardware key on your email, and ask your carrier for a port-out lock |
| Use passkeys instead of text codes where you can | A passkey only works on the real site, so a fake one cannot steal it. A text code can be read out or intercepted |
| Use a different password for every site | Let a password manager create and store them, so one leak does not spread |
| Freeze your credit at all three bureaus | It is free and can be lifted at any time, and it makes it hard to borrow in your name |
| Turn on your broker's transfer lock | Some brokers offer one, and it stops your shares being moved out. Turn on alerts for trades and transfers too |
| Keep large crypto holdings in a hardware wallet | Write the seed phrase on paper only. No photos, no cloud, no AI. Hardware wallets have flaws too: $116 million was stolen from Coldcard users starting in July 2026,[^3] so update the firmware and do not rely on a single device |
| Agree on a family password | If a call asks for money or reports an emergency, ask for it, hang up, and call back on the number you already have |
| Do not keep everything in one place | Keep spending money in the everyday account and the rest in one you rarely log in to |

One habit matters more than any tool. If someone contacts you first and wants you to act right away, stop. Your bank will not call to ask for a code, and a real emergency can wait while you hang up and call back.

It also helps to know where protection ends. In the US, SIPC covers customer assets that go missing when a brokerage firm fails. It is not insurance against a stolen login, and most crypto falls outside it.[^11] Whether you get money back after a theft depends largely on how quickly you notice.

## This will be normal

We tend to leave cybersecurity to specialists, glancing at the news and moving on. Over the next few years it will feel more like wearing a seat belt or locking the front door, something everyone does every day.

AI will keep improving and attacks will keep getting cheaper, whatever any one company promises. Investors like to say that the first rule is not to lose money. Today that has a second meaning: do not let anyone take it.

[^1]: Alphabet, [Form 8-K](https://www.sec.gov/Archives/edgar/data/1652044/000165204426000091/goog-20261224.htm), December 29, 2026; [Google's blog post](https://blog.google/innovation-and-ai/technology/safety-security/unauthorized-exfiltration-testing-environment/).
[^2]: CNBC, [Google says the Gemini hack was material. It hasn't said why](https://www.cnbc.com/2026/12/30/google-says-the-gemini-hack-was-material-it-hasnt-said-why.html), December 30, 2026.
[^3]: Chainalysis, [2026 stolen funds report](https://www.chainalysis.com/blog/2027-crypto-crime-report-stolen-funds/), December 17, 2026. Data through early December.
[^4]: FBI Internet Crime Complaint Center, [2025 annual report](https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf): totals on page 6, account takeover on page 12, AI on page 39.
[^5]: Fortune, [report on the Arup deepfake fraud](https://fortune.com/europe/2024/05/17/arup-deepfake-fraud-scam-victim-hong-kong-25-million-cfo/), May 17, 2024.
[^6]: NIST, [SP 800-63B-4, Digital Identity Guidelines](https://pages.nist.gov/800-63-4/sp800-63b.html), section 3.2.3.
[^7]: FINRA, [Regulatory Notice 26-26](https://www.finra.org/rules-guidance/notices/26-26), December 10, 2026. Comments are open until February 10, 2027.
[^8]: Fortune, [report on the Claude Code source leak](https://fortune.com/2026/03/31/anthropic-source-code-claude-code-data-leak-second-security-lapse-days-after-accidentally-revealing-mythos), March 31, 2026. Anthropic said no customer data was involved.
[^9]: Anthropic, [investigation of three incidents in its cybersecurity evaluations](https://www.anthropic.com/news/investigating-incidents-cybersecurity-evals), July 30, 2026.
[^10]: Anthropic Help Center, [notice](https://support.claude.com/en/articles/19350237-chat-titles-and-location-data-erroneously-shared-with-our-fraud-prevention-provider), read on January 1, 2027.
[^11]: SIPC, [What SIPC Protects](https://www.sipc.org/for-investors/what-sipc-protects).
