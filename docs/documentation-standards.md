# Documentation Standards and Methodology

## Purpose

This document defines the methods used to structure and maintain SecureLearn documentation. These references guide the documentation process; they do not imply certification or full compliance.

## Applied practices

- **Diátaxis:** Separate learning tutorials, task-oriented how-to guides, technical reference material, and explanatory documentation according to reader intent. Reference: https://diataxis.fr/
- **ISO/IEC/IEEE 26514:** Use as guidance for planning, structuring, reviewing, and maintaining user-facing information. Reference: https://www.iso.org/standard/77451.html
- **ISO/IEC/IEEE 42010:** Describe architecture through stakeholder concerns, viewpoints, views, relationships, and rationale. Reference: https://www.iso.org/standard/74393.html
- **C4 Model:** Use appropriately scoped context, container, component, and deployment diagrams rather than one overloaded architecture drawing. Reference: https://c4model.com/
- **ISO/IEC 25010:** Use quality characteristics to organize quality concerns and acceptance criteria where relevant. Reference: https://www.iso.org/standard/78176.html
- **NIST SP 800-218 (SSDF):** Use secure-development practices as a checklist for development and verification activities. Reference: https://csrc.nist.gov/pubs/sp/800/218/final
- **OWASP ASVS:** Use application-security verification topics to identify controls and evidence requirements. Reference: https://owasp.org/www-project-application-security-verification-standard/

## Documentation quality rules

1. Accuracy: every factual statement must be supported by implementation, configuration, test output, or an identified source.
2. Traceability: requirements map to implementation, verification, evidence, and status.
3. Reproducibility: commands and procedures state prerequisites and expected results.
4. Status clarity: Planned, In Progress, Implemented, Tested, and Accepted are distinct states.
5. Evidence integrity: preserve raw evidence and identify environment, date, revision, and operator.
6. Maintainability: update the relevant source-of-truth document when implementation changes.
7. Security: redact secrets and sensitive identifiers from documentation and evidence.
8. Separation of concerns: do not duplicate the same technical facts across multiple documents without a clear reason.

## Conformance statement

SecureLearn does not claim ISO certification, formal compliance with ISO/IEC/IEEE 26514 or 42010, full ISO/IEC 25010 conformance, NIST SSDF conformance, or OWASP ASVS verification. The references above are used as engineering guidance only.
