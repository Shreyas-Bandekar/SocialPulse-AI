# SocialPulse AI

SocialPulse AI is a college mini-project for exploring social media discussions through an easy-to-use analytics website. Users will be able to enter a topic or hashtag, choose a data source and time period, and view analysis without needing to create or upload a CSV file.

## Project goals

- Collect publicly available posts from Bluesky when the service is available.
- Prepare and analyze the project's existing datasets for clearly labelled sample demonstrations and development.
- Offer CSV upload only as an optional feature.
- Present sentiment, trending topics, engagement and other insights in an interactive dashboard.
- Avoid presenting unavailable data or unsupported demographic and social-network conclusions as facts.

## Planned technology

- **Frontend:** React, Tailwind CSS and Recharts
- **Backend:** Python and FastAPI
- **Database:** PostgreSQL
- **Data and analysis:** Pandas, scikit-learn and suitable NLP libraries
- **Live social data:** Bluesky API

## Planned pages

- Home and topic search
- Analysis options
- Analytics dashboard
- Sample data explorer
- About the project

## Development plan

The project will be built incrementally: inspect the supplied datasets, establish the project structure and database, implement dataset processing and API endpoints, then develop the frontend and analytics features. Live data collection, dashboard integration and testing will follow.

Dataset files are intended for development, model evaluation and sample demonstrations. Dashboard results should clearly indicate whether they came from live Bluesky data or a historical sample dataset.
