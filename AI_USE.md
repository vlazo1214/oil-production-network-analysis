Which AI tools you used and for what (coding, debugging, writing, brainstorming, as part of your model, etc.)
At least two specific cases where an AI tool was wrong, misleading, or unhelpful, and how you caught it
Which parts of the project you consider most fully your own thinking

# AI tool usage list
The AI tools we used were:
- Claude (Sonnet, Opus) for the following:
  - Web app + Simulation development 
  - ...<- FILL IN

# Anecdotal cases specifying AI mishaps
One case where AI (Sonnet specifically) was unhelpful was when I (Vivi) asked it whether Julia or Python would be a better fit for the backend, it told me advantages and disadvantages of both languages but did not end up making a decisive point whether to choose one over the other. I had to make the executive decision to deviate from my original query of using Julia for the backend and changing it to Python for practicality reasons.

Another case where AI was wrong/misleading/unhelpful ... <- FILL IN 

# Parts considered our own thinking
Prompt that kicked off the web application development:
```

i want to create a node web app with julia as a backend and docker for containerization.

I am aiming to answer the question "how did the events of the Russian-Ukraine conflict affect the global crude oil network from the years 2021 to 2024?"

i have a crude oil data from the years 2021 to 2024 from the CEPII-BACI database. the data is separated by year. four distinct networks could be created with this data.

i mainly would like to focus on testing network robustness with both node and edge removal. another aspect of focus would be general network analysis (centrality metrics, topology). robustness testing and simulations should be implemented while holding all other countries' consumption rates fixed.

create an interactive web app with these specifications.


```
