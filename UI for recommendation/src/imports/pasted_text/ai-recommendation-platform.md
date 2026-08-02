Do NOT redesign the existing UI.

The current layout, styling, spacing, color palette, and component library should remain largely unchanged.

Instead, transform the application from a game marketplace into an AI-powered Steam recommendation platform.

The application is no longer a store where users purchase games.

It is an intelligent recommendation dashboard built around a user's Steam library.

------------------------------------------------------------

GLOBAL CHANGES

Rename the application.

Instead of:

GAMESTORE

Use one of:

GameSense AI
GameMatch
SteamSense
NextPlay
PlayWise
GameOracle

(or make the name configurable.)

Update branding throughout the application.

------------------------------------------------------------

AUTHENTICATION

Replace the existing onboarding flow.

Instead of "Browse Store", "Discover", etc.

The first experience should be:

Connect your Steam Account

Large "Sign in with Steam" button.

After authentication automatically:

- Retrieve Steam profile
- Sync owned games
- Retrieve playtime
- Build recommendation profile
- Generate recommendations

Display an animated loading state while recommendations are generated.

------------------------------------------------------------

NAVIGATION BAR

Current:

Store
Community
Library
Achievements

Replace with:

Home

For You

Discover

Library

Insights

Search

Profile

Remove anything related to purchasing games.

------------------------------------------------------------

HOME PAGE

Replace "Featured This Week"

with

Recommended For You

Large hero banner.

Display:

Game artwork

Match %

Recommendation confidence

Reason recommendation exists

Example:

Because you played Elden Ring

Matches your RPG preferences

Players similar to you loved this game

Buttons:

View Details

Not Interested

Save For Later

------------------------------------------------------------

QUICK START SECTION

Replace:

Browse All Games

Top Rated

Trending

with

Sync Steam Library

Discover New Games

Recommendation Insights

These should explain the recommendation workflow instead of acting as store shortcuts.

------------------------------------------------------------

POPULAR RIGHT NOW

Keep the existing card layout.

Rename section:

Trending on Steam

Display

Trending games

Positive reviews

Genres

Steam rating

Recommendation confidence (if personalized)

------------------------------------------------------------

ADD NEW SECTIONS

Create a new section immediately below the hero.

Title:

Made Just For You

Horizontal scrolling recommendation cards.

Each card should include:

Game artwork

Match %

Confidence

Genres

Why recommended

Save

Hide

View Details

------------------------------------------------------------

DISCOVER SECTION

Replace store browsing.

Include:

Recommended by Genre

Because You Played

Hidden Gems

Recently Released

Highly Rated RPGs

Popular With Similar Players

Indie Picks

------------------------------------------------------------

LIBRARY PAGE

Instead of a purchased games list.

Display the user's Steam library.

Sections:

Recently Played

Most Played

Favorite Genres

Favorite Developers

Hours Played

Recently Synced

Search Library

------------------------------------------------------------

GAME DETAILS PAGE

Keep the existing layout.

Add AI recommendation information.

Include:

Recommendation Score

Confidence

Recommendation Explanation

Similar Games

Shared Genres

Shared Tags

Players Similar To You Also Played

Why This Was Recommended

------------------------------------------------------------

PROFILE PAGE

Display:

Steam Avatar

Steam Username

Steam Level

Games Owned

Hours Played

Favorite Genres

Favorite Developers

Recommendation History

Saved Recommendations

Feedback History

------------------------------------------------------------

NEW PAGE

Recommendation Insights

This should become one of the flagship pages.

Display:

Hybrid Recommendation Score

Recommendation Confidence

Genre Distribution

Playtime Distribution

Favorite Developers

Favorite Tags

Recommendation Diversity

Catalog Coverage

Last Steam Sync

Model Version

Hybrid Weight Breakdown

Collaborative Filtering

Content Similarity

Playtime Influence

This page should resemble an ML dashboard rather than a game store.

------------------------------------------------------------

SEARCH

Instead of searching products.

Search all Steam games.

Filters:

Genres

Tags

Developers

Publishers

Release Year

Steam Rating

Recommendation Score

Hide Owned Games

Show Only Recommended

------------------------------------------------------------

RECOMMENDATION CARD CHANGES

Remove:

Price

Discount

Buy

Cart

Purchase

Replace with:

Match %

Recommendation Confidence

Reason Recommended

Already Own

Save For Later

Hide

Not Interested

View Details

------------------------------------------------------------

REMOVE ALL STORE FEATURES

Completely remove:

Shopping cart

Checkout

Purchasing

Payment

Orders

Wishlist for purchasing

Sales banners

Discount-focused UI

Replace all commerce actions with recommendation-focused actions.

------------------------------------------------------------

FOOTER

Update messaging.

Examples:

Powered by AI

Steam Integration

Hybrid Recommendation Engine

Built using Machine Learning

Personalized using your Steam Library

------------------------------------------------------------

OVERALL GOAL

Keep the premium gaming aesthetic exactly as it is.

Do not redesign the visual language.

Simply evolve the application from a game storefront into an intelligent Steam recommendation platform.

The application should feel like Spotify Discover Weekly, Netflix Recommendations, and Steam Library combined into one modern AI-powered experience.