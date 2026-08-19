import reflex as rx
import os
import pandas as pd
import re
from config import DATA_PATH

def _compute_price(pid: int) -> int:
    """Same price logic used elsewhere in the app (home page, context builder)."""
    base = (int(pid) * 137 + 479) % 4500
    return max(199, base)


def _extract_price_ceiling(query: str) -> int | None:
    """Look for phrases like 'under 2000', 'below ₹1500', 'less than 3000'."""
    match = re.search(r'(?:under|below|less than|<)\s*₹?\s*([\d,]+)', query.lower())
    if match:
        try:
            return int(match.group(1).replace(',', ''))
        except ValueError:
            return None
    return None


def _extract_keywords(query: str, min_len: int = 3) -> list[str]:
    """Split query into words, dropping short/common words that cause false matches."""
    stopwords = {"the", "and", "for", "are", "you", "your", "have", "with", "this", "that"}
    return [w for w in re.findall(r'[a-z]+', query.lower()) if len(w) >= min_len and w not in stopwords]


def _get_relevant_products_context(user_query: str, data_path=DATA_PATH, top_n=8) -> str:
    """Search the product catalog based on the user's actual query.

    Falls back to top-rated products if no query-specific matches are found
    (e.g. generic greetings, or queries with no matching category/brand).
    """
    try:
        df = pd.read_csv(data_path)
        required = ['ProdID', 'Rating', 'Category', 'Brand']
        if not all(c in df.columns for c in required):
            return ""

        # drop rows with corrupted/invalid ProdID (int32 overflow artifacts in the dataset)
        df = df[(df['ProdID'] > 0) & (df['ProdID'] < 2_147_483_647)]

        query_lower = user_query.lower()
        price_ceiling = _extract_price_ceiling(query_lower)
        keywords = _extract_keywords(query_lower)

        category_match = df['Category'].fillna('').astype(str).str.lower().apply(
            lambda c: any(word in c for word in keywords)
        )
        brand_match = df['Brand'].fillna('').astype(str).str.lower().apply(
            lambda b: any(word in b for word in keywords)
        )
        keyword_filtered = df[category_match | brand_match]

        if not keyword_filtered.empty and price_ceiling is not None:
            keyword_filtered = keyword_filtered[
                keyword_filtered['ProdID'].apply(lambda pid: _compute_price(pid) <= price_ceiling)
            ]

        use_df = keyword_filtered if not keyword_filtered.empty else df

        agg = {'Rating': 'mean', "User's ID": 'count', 'Category': 'first', 'Brand': 'first'}
        if 'Product_Display_Name' in df.columns:
            agg['Product_Display_Name'] = 'first'

        stats = use_df.groupby('ProdID').agg(agg).rename(columns={"User's ID": 'Reviews'})
        top = stats.sort_values(by=['Rating', 'Reviews'], ascending=[False, False]).head(top_n).reset_index()

        if top.empty:
            fallback = _get_relevant_products_context("", data_path, top_n)
            fallback_products = fallback.split("\n", 1)[-1] if "\n" in fallback else fallback
            return "No products matched that specific search — here are our top-rated picks instead:\n" + fallback_products

        lines = []
        for _, row in top.iterrows():
            name = str(row.get('Product_Display_Name', f"{row['Brand']} {row['Category']}"))[:55]
            price = _compute_price(int(row['ProdID']))
            rating = round(float(row['Rating']), 1)
            lines.append(f"ProdID: {row['ProdID']} | Name: {name} | Brand: {row['Brand']} | Price: ₹{price:,} | Rating: {rating}⭐")

        label = "Products matching your search:" if not keyword_filtered.empty else "Top-rated products in our dataset:"
        return label + "\n" + "\n".join(lines)

    except Exception:
        return ""


class ChatState(rx.State):
    is_open: bool = False
    messages: list[dict[str, str]] = [
        {"role": "assistant", "content": "Hi! I'm your AI shopping assistant. Ask me about best sellers, recommendations, or any product!"}
    ]
    current_input: str = ""

    def toggle_chat(self):
        self.is_open = not self.is_open

    def send_message(self):
        if not self.current_input.strip():
            return

        user_text = self.current_input
        self.messages.append({"role": "user", "content": user_text})
        self.current_input = ""
        yield

        target_key = os.getenv("GROQ_API_KEY", "")
        if not target_key:
            self.messages.append({"role": "assistant", "content": "⚠️ Please set GROQ_API_KEY in your .env file and restart."})
            return

        try:
            import groq
            client = groq.Groq(api_key=target_key)

            product_context = _get_relevant_products_context(user_text)
            system_prompt = (
                "You are a helpful AI shopping assistant for an Indian e-commerce store. "
                "IMPORTANT RULES:\n"
                "1. Always use Indian Rupees (₹) for ALL prices. NEVER use $ or USD.\n"
                "2. NEVER output raw CSV data, column names, or table formats.\n"
                "3. Present product lists as a clean, readable bulleted list.\n"
                "4. CRITICAL: Every product you list MUST include a clickable Markdown link in the format: [View Product](/product/PROD_ID_HERE).\n"
                "5. Keep text responses friendly and concise.\n"
                "6. When asked about best-selling or top-rated products, use the data below.\n\n"
                + product_context
            )

            api_messages = [{"role": "system", "content": system_prompt}] + self.messages

            chat_completion = client.chat.completions.create(
                messages=api_messages,
                model="llama-3.1-8b-instant",
            )
            bot_response = chat_completion.choices[0].message.content
            self.messages.append({"role": "assistant", "content": bot_response})

        except Exception as e:
            self.messages.append({"role": "assistant", "content": f"API Error: {str(e)}"})


def chatbot() -> rx.Component:
    """Floating AI assistant for the E-commerce app."""
    return rx.box(
        rx.cond(
            ChatState.is_open,
            rx.card(
                rx.vstack(
                    # ── Header ────────────────────────────────────────────
                    rx.hstack(
                        rx.icon(tag="bot", color="blue"),
                        rx.heading("AI Assistant", size="4"),
                        rx.spacer(),
                        rx.button(
                            rx.icon("x"),
                            size="1",
                            variant="ghost",
                            on_click=ChatState.toggle_chat,
                        ),
                        width="100%",
                        border_bottom="1px solid #eaeaea",
                        padding_bottom="0.5rem",
                    ),

                    # ── Messages ──────────────────────────────────────────
                    rx.vstack(
                        rx.foreach(
                            ChatState.messages,
                            lambda m: rx.box(
                                rx.markdown(m["content"]),
                                background_color=rx.cond(
                                    m["role"] == "user", "blue.100", "gray.100"
                                ),
                                color=rx.cond(m["role"] == "user", "blue.900", "black"),
                                padding="0.75rem",
                                border_radius="lg",
                                align_self=rx.cond(
                                    m["role"] == "user", "flex-end", "flex-start"
                                ),
                                max_width="85%",
                                # Apply basic styling to links within markdown
                                sx={
                                    "p": {"margin_bottom": "0.5em", "font_size": "0.875rem"},
                                    "ul": {"padding_left": "1.25em"},
                                    "a": {"color": "#4f46e5", "font_weight": "bold", "text_decoration": "none"},
                                    "a:hover": {"text_decoration": "underline"}
                                }
                            ),
                        ),
                        width="100%",
                        height="380px",
                        overflow_y="auto",
                        padding_y="1rem",
                        align_items="stretch",
                        spacing="2",
                    ),

                    # ── Input ─────────────────────────────────────────────
                    rx.hstack(
                        rx.input(
                            placeholder="Ask about products...",
                            value=ChatState.current_input,
                            on_change=ChatState.set_current_input,
                            on_key_down=lambda e: rx.cond(
                                e == "Enter", ChatState.send_message(), rx.noop()
                            ),
                            width="100%",
                        ),
                        rx.button(
                            rx.icon("send"),
                            on_click=ChatState.send_message,
                            color_scheme="blue",
                        ),
                        width="100%",
                    ),

                    width="100%",
                    height="100%",
                    spacing="2",
                ),
                position="fixed",
                bottom="5rem",
                right="2rem",
                width="390px",
                shadow="2xl",
                border_radius="lg",
                z_index="2000",
                background_color="white",
            ),
        ),

        # ── FAB ───────────────────────────────────────────────────────────
        rx.button(
            rx.icon(tag="message-circle", size=24),
            position="fixed",
            bottom="2rem",
            right="2rem",
            size="4",
            border_radius="full",
            color_scheme="indigo",
            shadow="xl",
            on_click=ChatState.toggle_chat,
            z_index="2000",
        ),
    )
