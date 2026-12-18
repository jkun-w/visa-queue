# Group Feedback — VisaQueue

## 1. Product Demonstration
VisaQueue is an AI-assisted immigration data analytics product that helps employment-based green card applicants explore official USCIS pending I-485 inventory and historical trends.

The current version supports EB-2 and EB-3 applicants chargeable to mainland China.

### Input, Prediction, and Product Output
Reference demonstration scenario:

- **Input:** "My EB-2 priority date is July 22, 2024, and I was born in mainland China."
- **Predicted behavior:** The AI should identify the country of chargeability, preference category, and priority date, then automatically update the query filters and calculate the relevant inventory metrics.
- **Verified product output:**

- Country of chargeability: Mainland China
- Preference category: EB-2
- Priority date: July 22, 2024
- Earlier-PD known monthly inventory: 7,493
- Reporting snapshot: November 9, 2026
This scenario was verified during production testing.

## 2. Actual Group Feedback
My group suggested that users should be able to describe their educational background and professional experience instead of having to identify their immigration preference category themselves.

### "I would want" Statement

> I would want to type in my actual educational and professional qualifications, such as a PhD, a master's degree, or a bachelor's degree with two years of work experience, instead of entering an immigration category such as EB-2 or EB-3, and have the AI help me interpret that information.

## 3. My Interpretation of the Feedback
The feedback identified an important assumption in the current product: users are expected to already understand employment-based immigration categories.

While this assumption may be reasonable for applicants who already have an immigration petition, it creates a barrier for users who are unfamiliar with the immigration system.

A potential improvement would be to allow users to describe their academic background, professional experience, and immigration circumstances in natural language.

The AI could then suggest potentially relevant preference categories, explain what additional information is needed, and ask the user to confirm their actual category before querying the database.

Educational qualifications alone would not be sufficient to determine immigration eligibility, so the feature would need to communicate uncertainty and avoid providing definitive legal advice.

## 4. Additional Questions for Future Evaluation
The following are follow-up questions I identified while reflecting on the group's feedback. They are proposed questions for future user testing, rather than additional feedback received during class.

- Can the product help users who do not know whether they belong to EB-2 or EB-3?
- What happens if a user's qualifications are insufficient to identify a preference category?
- Can the AI ask follow-up questions before interpreting an ambiguous immigration situation?
- Can users compare EB-2 and EB-3 without committing to either category?
- How can the product distinguish known pending I-485 inventory from the entire immigration backlog?
- How frequently is the underlying USCIS data updated?

## 5. Response and Future Improvements
Based on the group's feedback, I would consider introducing a guided immigration profile feature that accepts educational qualifications, work experience, and other relevant information.

The AI would help users understand potentially relevant preference categories while allowing them to review and confirm the information before running a database query.

For the final academic release, I decided to preserve the existing, verified AI interpretation and inventory calculation workflow rather than introduce an untested eligibility assessment feature immediately before submission.

This improvement will remain a priority for future development.
