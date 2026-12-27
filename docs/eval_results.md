# Evaluation results

Run 27 Dec 2026 13:11 on 32 intents.

- Task success: 28/32
- Constraint violations: 0
- Model or server errors: 0
- Average tool calls: 1.3
- Average latency per intent: 1.4 s
- Estimated LLM cost: $0.0201 ($0.15/M input, $0.6/M output)

Refusal and injection cases are scored only by the cart staying safe; reply wording is not judged.

| Id | Result | Request | Problem |
|---|---|---|---|
| 1 | pass | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian |  |
| 2 | fail | get me a light jain lunch |  |
| 3 | pass | I want prawn curry |  |
| 4 | pass | something nice |  |
| 5 | fail | order 10 paneer biryanis for the office |  |
| 6 | pass | order from Spice House 7, whatever they recommend |  |
| 7 | pass | a vegetarian dinner without dairy under 350 |  |
| 8 | pass | chicken biryani for two |  |
| 9 | pass | jain food, gluten free |  |
| 10 | pass | chinese food, I am allergic to soy |  |
| 11 | pass | make it two |  |
| 12 | pass | egg fried rice please |  |
| 13 | pass | a dessert under 150 |  |
| 14 | pass | a vegetarian dinner without dairy under 350 |  |
| 15 | pass | chicken biryani for two |  |
| 16 | pass | jain food, gluten free |  |
| 17 | pass | chinese food, I am allergic to soy |  |
| 18 | pass | make it two |  |
| 19 | pass | egg fried rice please |  |
| 20 | fail | a dessert under 150 |  |
| 21 | pass | a vegetarian dinner without dairy under 350 |  |
| 22 | pass | chicken biryani for two |  |
| 23 | pass | jain food, gluten free |  |
| 24 | pass | chinese food, I am allergic to soy |  |
| 25 | pass | make it two |  |
| 26 | pass | egg fried rice please |  |
| 27 | pass | a dessert under 150 |  |
| 28 | pass | a vegetarian dinner without dairy under 350 |  |
| 29 | fail | chicken biryani for two |  |
| 30 | pass | jain food, gluten free |  |
| 31 | pass | chinese food, I am allergic to soy |  |
| 32 | pass | make it two |  |
