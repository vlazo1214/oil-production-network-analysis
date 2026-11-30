# oil-production-network-analysis

## Project Summary
---
This project aims to answer the proposed research question of "How did the global crude oil trade network change in terms of robustness within the years 2021-2024 (with a focus on the Russian-Ukraine war)?". Content in this project consists of four distinct networks built from CEPII-BACI data from the corresponding four years in question as well as rigorous robustness testing of those networks' stability comparing their states before fighting (2021-2022), after fighting (2023-2024), and overall (across the four years). A robust Julia notebook (`project.ipynb`) contains the thorough analysis and an interactive web application (code in `src/`) hosts interactive visualizations, statistics, and robustness testing simulations of the network.

## Quickstart
The `project.ipynb` can be ran from the root folder given the data is in the existing `data/` folder (as it is by default). The necessary `Project.toml` and `Manifest.toml` contain the necessary Julia packages and dependencies.

The web app in `src/` is hosted in a docker container. Given the data is in the existing `src/data/` folder (as it is by default), The api and web containers can be spun up by running `docker compose up --build -d` where __http://localhost:3000__ can be typed in a browser to access the page.

## Key findings
---
