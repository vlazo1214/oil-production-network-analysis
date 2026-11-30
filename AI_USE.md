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

# Parts considered fully our own thinking
The most substantial part of the project that was our own thinking was how to analyze the four networks: 

```
main ideas for analysis:

- analyze each year's network
  - general
  - robustness
- after each individual year has been analyzed
  - compare the states of 2021 and 2022 and analyze how robust the network was in a two year span
    - this allows us to see the network's strength and resilience BEFORE actual fighting happened
  - compare the states of 2023 and 2024
    - this allows us to see the network's strength and resilience AFTER actual fighting happened
- after each pair of years has been analyzed:
  - overall how did the network's strength and resilience change over 4 years

how we could use 2021-2022 is 

- general analysis
  - nodes with highest eigenvector centrality, other relevant centrality measures
- robustness testing:
  - if you were to remove certain countries or trade routes (edges) how did that affect the network in those years
  - when removing a node, analyze how the node's neighbors were affected (local) seeing how sensitive nodes are and the entire network (global)

compare to fighting happened in 2023-2024

- general analysis
- robustness testing:
  - if you were to remove certain countries or trade routes (edges) how did that affect the network in those years
```
This plan for analysis is what served to be the basis of the entire project. In order to come up with this, we had to take into consideration our (at the time) current goal (analyzing crude oil trade network during the Russian-Ukraine war). 

For the web app, the initial prompt that was used to get something in the browser was my (Vivi) own thinking. I was aiming to get the most out of my tokens on the first prompt so that there was a solid foundation point. 
Prompt that kicked off the web application development:
```

i want to create a node web app with julia as a backend and docker for containerization.

I am aiming to answer the question "how did the events of the Russian-Ukraine conflict affect the global crude oil network from the years 2021 to 2024?"

i have a crude oil data from the years 2021 to 2024 from the CEPII-BACI database. the data is separated by year. four distinct networks could be created with this data.

i mainly would like to focus on testing network robustness with both node and edge removal. another aspect of focus would be general network analysis (centrality metrics, topology). robustness testing and simulations should be implemented while holding all other countries' consumption rates fixed.

## Mintra's Individual AI Use and Contributions

I used ChatGPT to assist with Julia coding, debugging, code organization, understanding network science concepts, exploring analytical methods, and refining the interpretation of results.

### Cases where AI was misleading or unhelpful

**1. Unnecessary analytical complexity**

ChatGPT suggested additional node-removal strategies and evaluation metrics without sufficiently considering their relevance to our research questions. I questioned the necessity of these methods and asked ChatGPT to revisit my teammate's original code. My intention was to preserve the existing work and make modifications only where necessary.

**2. Insufficient metrics for network fragmentation**

ChatGPT suggested focusing on LWCC Fraction and Volume Fraction to simplify the robustness analysis. I questioned how these two metrics could tell us how many disconnected groups emerged after node removal. ChatGPT acknowledged that neither metric could directly answer this question. This led to further discussion about the importance of connected components and isolated nodes.

### Parts considered my own thinking

The most substantial part of my own thinking was evaluating whether the proposed analytical methods were meaningful in the context of our research questions and real-world crude oil trade.

I questioned the necessity of different network metrics, the selection of node-removal strategies, and the practical interpretation of network centrality. I also considered the distinction between trade volume, oil production, and physical oil transportation.

Rather than automatically accepting AI-generated suggestions, I reviewed their relevance and challenged them when their purpose or interpretation was unclear.

create an interactive web app with these specifications.


```

