# SocialPulse AI System Architecture

The diagram separates the live application flow from the offline model-development workflow. Fetched Bluesky posts are analyzed for display but are persisted only when a user selects them for collection.

```mermaid
flowchart LR
    subgraph User["User Layer"]
        Browser["User / Browser"]
    end

    subgraph Frontend["Frontend - React + Vite"]
        React["React Application"]
        Views["Dashboard<br/>Sentiment Analyzer<br/>Sentiment Charts<br/>Prediction History<br/>Bluesky Explorer<br/>Hash-based Navigation"]
        Axios["Axios API Client"]
        React --> Views
        Views --> Axios
    end

    subgraph Backend["Backend - FastAPI"]
        API["FastAPI Routes"]
        Health["Health API<br/>GET /health"]
        Model["Model Information API<br/>GET /api/sentiment/model-info"]
        Predict["Sentiment Prediction API<br/>POST /api/sentiment/predict"]
        History["Prediction History API<br/>GET /api/sentiment/history"]
        Stats["Sentiment Statistics API<br/>GET /api/sentiment/stats"]
        BlueskyFeed["Bluesky Feed API<br/>GET /api/bluesky/feed"]
        BlueskyCollect["Bluesky Collection API<br/>POST /api/bluesky/collect"]
        BlueskyData["Collected Posts / Stats / Status APIs<br/>GET /api/bluesky/posts<br/>GET /api/bluesky/stats<br/>GET /api/bluesky/status"]
        BlueskySearch["Bluesky Search API<br/>GET /api/bluesky/search"]
        API --> Health
        API --> Model
        API --> Predict
        API --> History
        API --> Stats
        API --> BlueskyFeed
        API --> BlueskyCollect
        API --> BlueskyData
        API --> BlueskySearch
    end

    subgraph ML["Runtime Sentiment Pipeline"]
        Input["Input Text"]
        Transform["Text Preprocessing<br/>and Feature Transformation"]
        WordTFIDF["Word TF-IDF"]
        CharTFIDF["Character TF-IDF"]
        FeatureUnion["FeatureUnion"]
        LinearSVC["Tuned LinearSVC"]
        Classes["Positive / Neutral / Negative"]
        Artifacts["Loaded Artifacts<br/>tfidf_vectorizer.joblib<br/>sentiment_model.joblib"]
        Input --> Transform
        Transform --> WordTFIDF
        Transform --> CharTFIDF
        WordTFIDF --> FeatureUnion
        CharTFIDF --> FeatureUnion
        FeatureUnion --> LinearSVC
        Artifacts -. loads startup artifacts .-> LinearSVC
        Artifacts -. loads startup artifacts .-> FeatureUnion
        LinearSVC --> Classes
    end

    subgraph Database["Database - PostgreSQL"]
        PG["PostgreSQL"]
        SentimentTable["sentiment_predictions<br/>id, input_text, sentiment_label,<br/>sentiment_id, created_at"]
        CollectedTable["collected_bluesky_posts<br/>uri (unique), cid, text, author_hash,<br/>engagement, language, sentiment,<br/>query, collected_at"]
        RunTable["bluesky_collection_runs<br/>query, status, counts, cursor,<br/>timestamps, error_message"]
        PG --> SentimentTable
        PG --> CollectedTable
        PG --> RunTable
    end

    subgraph External["External Service"]
        Bluesky["Bluesky Public API<br/>app.bsky.feed.searchPosts"]
    end

    subgraph Offline["Offline Model Development"]
        Raw["Raw Datasets<br/>Tweets.csv<br/>TweetEval_Sentiment.csv<br/>bluesky_posts.csv"]
        Clean["01 Data Cleaning"]
        EDA["02 Exploratory Data Analysis"]
        Baseline["03 Baseline Sentiment Model"]
        Compare["04 Advanced Model Comparison"]
        Best["Optimized LinearSVC Artifacts<br/>models/best_sentiment_model"]
        Raw --> Clean
        Clean --> EDA
        EDA --> Baseline
        Baseline --> Compare
        Compare --> Best
        Best -. production startup loading .-> Artifacts
    end

    Browser --> React
    Axios -->|"HTTP / JSON"| API

    Predict -->|"text"| Input
    Classes -->|"classification"| Predict
    Predict -->|"save prediction"| SentimentTable

    History -->|"read limit + offset"| SentimentTable
    Stats -->|"aggregate counts"| SentimentTable
    SentimentTable --> History
    SentimentTable --> Stats
    History -->|"JSON"| Axios
    Stats -->|"JSON"| Axios
    Model -->|"model labels"| Axios
    Health -->|"model + DB status"| Axios

    BlueskyFeed -->|"search + cursor"| Bluesky
    BlueskySearch -->|"search + cursor"| Bluesky
    Bluesky -->|"public posts + next cursor"| BlueskyFeed
    BlueskyFeed -->|"posts without persistence"| Input
    Classes -->|"display sentiment"| BlueskyFeed

    BlueskyFeed -->|"check existing URIs"| CollectedTable
    CollectedTable -->|"collected status"| BlueskyFeed
    BlueskyCollect -->|"selected post text"| Input
    Classes -->|"sentiment label"| BlueskyCollect
    BlueskyCollect -->|"persist selected posts"| CollectedTable
    BlueskyCollect -->|"record run metadata"| RunTable
    BlueskyData -->|"read collection data"| CollectedTable
    BlueskyData -->|"read run counts/status"| RunTable
    CollectedTable -->|"JSON"| BlueskyData
    RunTable -->|"JSON"| BlueskyData

    Axios -->|"dashboard views and actions"| React
```

## Runtime data flows

1. The user enters text in React. Axios sends `POST /api/sentiment/predict`; FastAPI transforms the text, runs the loaded LinearSVC model, and stores the prediction in `sentiment_predictions`.
2. Dashboard history and statistics requests read PostgreSQL and return JSON to React charts and cards.
3. The Bluesky Explorer sends keyword or hashtag searches to FastAPI. FastAPI calls the public Bluesky search endpoint and applies cursor pagination.
4. Fetched posts receive runtime sentiment classifications for display. They remain non-persistent until the user selects posts and calls `POST /api/bluesky/collect`.
5. Collection writes unique selected post URIs to `collected_bluesky_posts` and run details to `bluesky_collection_runs`.

## Offline model-development flow

The four notebooks in `notebooks/` prepare datasets, compare models, and produce the artifacts under `models/best_sentiment_model/`. These notebooks do not run during API requests. FastAPI loads the production artifacts when the application lifespan starts.
