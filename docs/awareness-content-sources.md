# SecureLearn Awareness Content — Sources and Editorial Notes

## 1. Adapted source material

The Academy modules and original question bank are adapted from:

- Repository: https://github.com/Ksnaik1702/Cybersecurity-Awareness-Threat-Intelligence-Dashboard
- Source data: `awareness/modules.json` (15 modules) and `awareness/quiz_questions.json` (32 questions).
- Inspected Git blob identifiers recorded by the team:
  - Modules: `cc482a69c07e48b3280e7950a61276427d52d6e8`
  - Questions: `76dbb81a05aee96ae00b632c8c5979c42c0c8cd2`

The team reports that permission was obtained from a contributor. The source repository did not expose a root LICENSE file during inspection. This documentation therefore records attribution and the reported permission; it does not claim an OSI-approved or other formal open-source license.

Only awareness education, quizzes and result feedback are used. Threat intelligence feeds, IOC workflows, threat-actor tracking and SOC operations are excluded.

## 2. Official editorial references

These sources were used to check selected claims and clarify wording. They are not claimed as the origin of every imported question.

1. **NIST — Phishing guidance**
   https://www.nist.gov/itl/smallbusinesscyber/guidance-topic/phishing
   Supports recognition of urgency, suspicious sender identities, requests for sensitive information, independent verification, reporting and phishing-resistant MFA.

2. **CISA — Phishing General Security Postcard**
   https://www.cisa.gov/sites/default/files/2024-02/Update%20to%20Phishing%20General%20Security%20Postcard_01.01.2024.pdf
   Supports the practical advice to pause before urgent requests, verify links and report suspicious messages.

3. **NIST — Multi-Factor Authentication guidance**
   https://www.nist.gov/itl/smallbusinesscyber/guidance-topic/multi-factor-authentication
   Explains the distinct factor categories and why phishing-resistant authentication is stronger than manually entered codes.

4. **CISA — Implementing Phishing-Resistant MFA**
   https://www.cisa.gov/sites/default/files/publications/fact-sheet-implementing-phishing-resistant-mfa-508c.pdf
   Explains MFA fatigue and differences in resistance between MFA methods.

5. **NIST SP 800-63B**
   https://pages.nist.gov/800-63-4/sp800-63b.html
   Supports the distinction between phishing-resistant cryptographic authentication and manually entered OTP outputs.

6. **FBI — Stay Safe Online: Simple Tips for Adults**
   https://www.fbi.gov/how-we-can-help-you/online-safety/stay-safe-online-simple-tips-for-adults
   Supports unique passphrases, password managers, MFA, safe downloads, updates, privacy and independent verification of suspicious requests.

## 3. Editorial corrections applied

- Classified the 32 questions by actual intent: 14 scenario-style prompts and 18 direct knowledge MCQs. The interface now displays the correct type.
- Removed the absolute claim that FIDO2 makes phishing impossible; wording now says it substantially resists ordinary credential-phishing proxy attacks through origin binding.
- Reworded the ransomware question that incorrectly used “defensive ransomware attack”.
- Qualified ransomware isolation guidance and directs users to report through a separate trusted device/channel.
- Qualified consumer AI data-handling language: retention/training depends on service, account type and privacy settings; users must follow organizational approval and data-classification rules.
- Clarified that open Wi-Fi risk does not mean all HTTPS traffic is readable; HTTPS protects traffic to correctly authenticated sites, while rogue networks and unencrypted traffic remain risks.
- Corrected the WPA3 explanation: WPA3-Personal uses SAE; WPA3-Enterprise can support an optional 192-bit security mode when configured.
- Replaced the SOC Tier 1 analyst operations question with a user-focused question about useful facts to include when reporting a suspicious email.
- Simplified the Quishing question to describe QR codes concealing fraudulent destinations, without the unrelated “emerging threat intelligence” framing.

## 4. Category coverage

Quiz categories: Phishing, Passwords, MFA, Social Engineering, Safe Browsing, Ransomware, Privacy, Wi-Fi, Mobile Security and Incident Reporting.

All quiz categories have a corresponding Academy topic. Five Academy modules have no corresponding quiz category in the source bank: Software Updates, Removable Media, Remote Work, Cloud Security and AI Scams. They remain learning modules; no unsupported questions were invented to fill the gap.

## 5. Editorial limitations

- The question bank is introductory educational material, not a substitute for organizational policies or incident-response procedures.
- Some imported questions use enterprise terminology (for example SOC, FIDO2, AiTM, WPA3-Enterprise). Module content should explain specialist terms before use in a beginner-facing deployment.
- The 14 scenario-style classification refers to the question stem itself presenting a situation; separate scenario-context fields are optional and currently null.
- Review the final wording with the project reviewers before public release, especially organization-specific instructions such as whom to notify during an incident.
