s stepns# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

We take all security vulnerabilities seriously. Thank you for improving the security of our open source software. We appreciate your efforts and responsible disclosure and will make every effort to acknowledge your contributions.

### Reporting Process

If you discover a security vulnerability, please report it to our security team by emailing [s.roy@getstan.app](mailto:s.roy@getstan.app). Please do not report security vulnerabilities through public GitHub issues, discussions, or pull requests.

In your report, please include:

- A description of the vulnerability
- Steps to reproduce the issue
- The impact of the vulnerability
- Any mitigations if known
- Your contact information (optional)

### Response Time

We will acknowledge your email within 48 hours and will send a more detailed response within 72 hours indicating the next steps in handling your report. After the initial reply to your report, we will endeavor to keep you informed of the progress towards a fix and full announcement, and may ask for additional information or guidance.

### Disclosure Policy

- When the security team receives a security bug report, we will assign it to a primary handler. This person will coordinate the fix and release process.
- The team will confirm the problem and determine the affected versions.
- The team will audit code to find any potential similar problems.
- Fixes will be prepared for all releases which are still under maintenance. These fixes will be released as quickly as possible.
- Once a fix is released, we will publish a security advisory on GitHub.

### Safe Harbor

Any activities conducted in a manner consistent with this policy will be considered authorized conduct and we will not initiate legal action against you. If legal action is initiated by a third party against you in connection with activities conducted under this policy, we will take steps to make it known that your actions were conducted in compliance with this policy.

## Security Best Practices

### For Users

- Always keep your dependencies up to date
- Never expose sensitive environment variables in your code or version control
- Use strong, unique passwords for all services
- Enable two-factor authentication where available
- Regularly back up your data

### For Developers

- Follow the principle of least privilege
- Validate all user inputs
- Use parameterized queries to prevent SQL injection
- Implement proper CORS policies
- Use secure headers (e.g., Content-Security-Policy, X-Content-Type-Options)
- Keep all dependencies up to date
- Use environment variables for sensitive configuration
- Implement proper error handling that doesn't leak sensitive information

## Security Updates

Security updates will be released as patch versions (e.g., 1.0.1, 1.0.2) and will be clearly marked in the changelog. We recommend always running the latest patch version of the software.

## Contact

For any security-related questions, please contact [s.roy@getstan.app](mailto:s.roy@getstan.app).

## Credits

We would like to thank all security researchers and users who report security vulnerabilities to us.
