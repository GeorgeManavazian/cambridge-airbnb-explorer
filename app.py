"""
Name: George Manavazian
Section: CS230-5
Dataset: Inside Airbnb, Cambridge MA listings (airbnb_camb_listings.csv and reviews (airbnb_camb_reviews.csv)

Description: An interactive Streamlit app for a visitor choosing where to stay in
Cambridge, MA. Four tabs walk the user through setting a budget, picking a room
type, checking reviews and the busiest time of year, and ending with a list and
map of the 25 best-reviewed places that fit.

LLM used: Claude (Anthropic), through Claude Code.
References: Inside Airbnb (insideairbnb.com), Streamlit, pandas, matplotlib,
and pydeck documentation.
"""
# Run with: streamlit run app.py).

import pandas as pd
import streamlit as st
import pydeck as pdk
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

DATA_FILE = "airbnb_camb_listings.csv"


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE)

    # Throw away every row where the price box is empty.
    df = df.dropna(subset=["price"])

    # Keep only the columns the app uses.
    df = df[["id", "name", "neighbourhood", "room_type", "price", "latitude",
             "longitude", "minimum_nights", "number_of_reviews",
             "availability_365"]]


    #[STR_CLEAN] IDENTIFY & EXPLAIN
    # cleans up the listing names to make them more readable and consistent.
    # fixes issues like extra spaces, inconsistent capitalization, and unwanted characters.
    # trims the ends of the name, turns double spaces into one and capitalizes names that are all upper or lower case.
    # Example: "- AMAZING HARVARD SQUARE SUITE -" becomes "Amazing Harvard Square Suite"

    df["name"] = df["name"].str.strip()
    df["name"] = df["name"].str.split().str.join(" ")
    fix_caps = df["name"].str.isupper() | df["name"].str.islower()
    df.loc[fix_caps, "name"] = df.loc[fix_caps, "name"].str.title()
    df["name"] = df["name"].str.replace('"', "", regex=False)
    df["name"] = df["name"].str.strip(" -")

    return df


@st.cache_data
def load_reviews():
    #treat the date column as real dates not plain text
    return pd.read_csv("airbnb_camb_reviews.csv", parse_dates=["date"])


st.title("Cambridge Airbnb Explorer")

# If the file is missing or can't be read, show an error message and stop the app
try:
    df = load_data()
    reviews = load_reviews()
except FileNotFoundError:
    st.error("Data file not found. Make sure both CSV files are in the same folder as app.py.")
    st.stop()

plt.style.use("dark_background")

#[REUSE_FUNC] IDENTIFY & EXPLAIN
# make_chart is a function that creates a matplotlib chart with a see through background and customized styling.
# It has a default parameter, figsize=(8, 5) which means it will create a chart with those dimensions if no other size is specified.
# Example: make_chart("Price per night ($)", "Number of listings") calls it with those labels and gets a customized chart.
# I did this becasue i have more than one chart in the app and wanted to avoid repeating the same code for each chart, so I made a function that can be reused because I wanted them to follow the same design pattern
def make_chart(xlabel, ylabel, figsize=(8, 5)):
    fig, ax = plt.subplots(figsize=figsize)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(axis="both", pad=10, length=0)
    ax.set_xlabel(xlabel, labelpad=12)
    ax.set_ylabel(ylabel, labelpad=12)
    return fig, ax


tab1, tab2, tab3, tab4 = st.tabs([
    "1. Budget",
    "2. Room type",
    "3. Reviews & timing",
    "4. Your perfect spots",
])


# ---------- TAB 1: BUDGET ----------
with tab1:
    st.header("Step 1: What's your budget?")
    
    # Draw a slider with two handles and save what the user picks as price_range
    price_range = st.slider(
        "Price per night ($)",
        min_value=0,
        max_value=1000,
        value=(100, 300),
    )
    
    # Keep only the listings whose price is at least the low handle and at most the high handle
    in_budget = df[(df["price"] >= price_range[0]) & (df["price"] <= price_range[1])]
    # Calculate what percent of all listings are in budget
    share_in_budget = len(in_budget) / len(df) * 100

    col1, col2, col3 = st.columns(3)
    col1.metric("Listings in your budget", len(in_budget))
    col2.metric("Share of all listings", f"{share_in_budget:.0f}%")
    col3.metric("Median price", f"${df['price'].median():.0f}")

    #[INPUT_CHECK] AUGMENT
    # the Ai wrote the check that makes sure there is a lising in the budget range by checking if the in budget table is empty or not
    #I added a check to make sure the user actually picked a range, because if they pick the same number for min and max, that would be a little too constricing so I gave them a warning to make a wider range

    if price_range[0] == price_range[1]:
        st.warning("Must pick a price range to see listings. Use the slider above.")

    if in_budget.empty:
        st.info("No listings cost between $" + str(price_range[0]) + " and $" + str(price_range[1]) + ". Try widening your price range.")

    st.subheader("Where does your budget sit?")


    # Take just the price column for listings that cost $1,000 or less
    prices = df[df["price"] <= 1000]["price"]

    # Get a blank styled chart with these two labels
    fig_price, ax_price = make_chart("Price per night ($)", "Number of listings")

    # Draw bars showing how many listings fall in each $50 price bucket in grey
    ax_price.hist(prices, bins=range(0, 1050, 50), color="#8a8f98")
    # Paint a see-through red band over the user's chosen price range. This creates the effect of highlighting the user's budget range on the chart
    ax_price.axvspan(price_range[0], price_range[1], color="#FF5A5F", alpha=0.35, label="Your budget")

    ax_price.legend(frameon=False)

    st.pyplot(fig_price)
    st.caption(
        "Cautions: listings above $1,000 a night are left out of this chart and "
        "listings with no listed price are not counted anywhere in the app."
    )


# ---------- TAB 2: ROOM TYPE ----------
with tab2:
    st.header("Step 2: What kind of place do you want?")

    room_options = ["Entire home/apt", "Private room"]

    # showing what your budget gets you
    col_a, col_b = st.columns(2)
    # Go through the two spaces and the two room types together one pair at a time
    for column, room in zip([col_a, col_b], room_options):
        # Keep the in-budget listings that are this room type
        of_this_type = in_budget[in_budget["room_type"] == room]
        # Show a card with the room type name and how many listings it has
        column.metric(room, f"{len(of_this_type)} listings")

    #[LIST_COMP] Revise / Rewrite 
    # I replaced 7 with one line. Originally it copied the same pattern once per room type. 
    # Now it goes through each room type in room_options and keeps it only if the box is ticked off.
    # Example: if the user unticks Entire home/apt, then room_types becomes only Private room.
    room_types = [room for room in room_options if st.checkbox(room, value=True)]

    # Keep the in-budget listings whose room type is one of the ticked ones 
    matches = in_budget[in_budget["room_type"].isin(room_types)]

    # If the user ticked nothing
    if len(room_types) == 0:
        # show yellow message asking them to tick something.
        st.warning("Pick at least one room type to see listings.")
    # Otherwise if nothing fits the budget and room type
    elif matches.empty:
        #show a message telling them to widen their budget.
        st.warning("No listings match your price range and room type. Go back to Step 1 and widen your budget.")
    else:

        # Take ALL listings that are the ticked room types
        right_room = df[df["room_type"].isin(room_types)]
        # Sort them into neighbourhood piles and average each pile's price abd make it a whole number
        by_area = right_room.groupby("neighbourhood")["price"].mean().round(0).astype(int)
        # Turn the neighbourhood names from labels into a normal column
        by_area = by_area.reset_index()
        by_area.columns = ["Neighbourhood", "Average price ($)"]

        fig, ax = make_chart("Average price per night ($)", "Neighbourhood")

        # Sort the neighbourhoods from cheapest to priciest so the priciest ends up on top
        chart_data = by_area.sort_values("Average price ($)")
        ax.barh(chart_data["Neighbourhood"], chart_data["Average price ($)"], color="#FF5A5F")
        
        ax.set_title("Average Nightly Price by Neighbourhood")

        st.pyplot(fig)
        st.caption(
            "Caution: each bar averages every listing of the room types you ticked, not just your budget. A few very expensive listings can pull an average up."
        )


# ---------- TAB 3: REVIEWS AND TIMING ----------
with tab3:
    st.header("Step 3: Which places are best reviewed?")

    # Draw a slider and save the number of reviews the user wants at minimum
    min_reviews = st.slider("Minimum number of reviews", 0, 300, 50)
    # Draw a slider and save the fewest open days a year the user will accept
    min_days = st.slider("Minimum days available per year", 0, 365, 100)
    st.caption(
        "Reviews are a rough sign that guests liked a place, but a new listing may have few reviews "  
        "simply because it is new."                                                                     
    )
    
    # Start from the listings that fit budget and room type and keep only the ones that also pass both rules below
    well_reviewed = matches[
        (matches["number_of_reviews"] >= min_reviews)
        & (matches["availability_365"] >= min_days)
    ]
    
    # Sort those by review count and keep only the top 10
    top_ten = well_reviewed.sort_values("number_of_reviews", ascending=False).head(10)

    # If no listings passed the rules
    if well_reviewed.empty:
        # show a message telling the user to loosen them
        st.info("No listings pass those filters. Try lowering the sliders, or widen your budget in Step 1.")
    else:
        st.header("Top 10")
        # show a table of the top 10 with just these columns
        st.dataframe(top_ten[["name", "neighbourhood", "price", "number_of_reviews", "availability_365"]])

    st.subheader("What's the busiest time of year?")

    # Keep only reviews written on or after September 1 2024
    recent = reviews[reviews["date"] >= "2024-09-01"]

    # Keep only the reviews that belong to listings that passed the rules
    mine = recent[recent["listing_id"].isin(well_reviewed["id"])]

    # Make a list of every month from Sep 2024 to Aug 2026
    all_months = pd.period_range("2024-09", "2026-08", freq="M")
    
    # Turn each review date into its month and count the reviews per month and put 0 for months with none
    by_month = mine.groupby(mine["date"].dt.to_period("M")).size().reindex(all_months, fill_value=0)

    fig2, ax2 = make_chart("Date", "Number of reviews")

    ax2.plot(all_months.to_timestamp(), by_month.values, color="#FF5A5F", linewidth=2, marker="o", markersize=5)

    ax2.grid(axis="y", alpha=0.2)

    ax2.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))

    st.pyplot(fig2)
    st.caption(
        "Caution: this counts reviews, not stays, and not every guest leaves a review, so it shows how busy "
    )


# ---------- TAB 4: YOUR PERFECT SPOTS ----------
with tab4:
    st.header("Your perfect spots!")

    # If no listings passed all the rules
    if well_reviewed.empty:
        # show a message telling the user to loosen their filters.
        st.info("Nothing to show yet. Loosen your filters in Steps 1 to 3.")
    else:
        # Sort the passing listings by review count and keep only the top 25
        top_25 = well_reviewed.sort_values("number_of_reviews", ascending=False).head(25)

        # Say how many listings fit and that these are the 25 with the most reviewsa
        st.write(f"Out of {len(well_reviewed)} listings that fit, here are the 25 with the most reviews:")
        # Show a table of the top 25 with just these columns
        st.dataframe(top_25[["name", "neighbourhood", "room_type", "price", "minimum_nights", "number_of_reviews"]])

        st.subheader("Where they are")

        # Describe the dots on the map
        dots = pdk.Layer(
            "ScatterplotLayer",                      
            data=top_25,                             # Use the top 25 listings as the dots
            get_position=["longitude", "latitude"],  # Where to put each dot (longitude first, then latitude)
            get_radius=25,                           # Dot size in meters
            radius_min_pixels=5,                     # dot smaller than 5 pixels
            radius_max_pixels=10,                    # dot bigger than 10 pixels
            get_fill_color=[255, 90, 95, 160],       # Dot color
            pickable=True,                           # Let the mouse hover over dots to show the tooltip
        )

        # Describe where the map starts
        view = pdk.ViewState(
            latitude=42.3736,    # the middle of Cambridge
            longitude=-71.1097,  
            zoom=12,             
        )

        # Draw the map on the page
        st.pydeck_chart(
            pdk.Deck(                                # Build the map from the pieces below
                layers=[dots],                       # Put our dots layer on the map
                initial_view_state=view,             # Start the camera where we said
                # The hover box text: name, price, room type, and review count, one per line
                tooltip={"text": "{name}\n${price} per night\n{room_type}\n{number_of_reviews} reviews"},
            )
        )
