from openai import OpenAI
from django.conf import settings
from myapp.models import Product, Category


def get_product_context():
    products = Product.objects.all()
    categories = Category.objects.all()

    context = "Available Categories:\n"
    for cat in categories:
        context += f"- {cat.name}\n"

    context += "\nAvailable Products:\n"
    for product in products:
        stock_status = "In Stock" if product.stock > 0 else "Out of Stock"
        if product.is_low_stock:
            stock_status = f"Low Stock ({product.stock} left)"
        context += f"- {product.name}: ${product.price} ({stock_status}) - {product.category.name}\n"
        context += f"  Description: {product.description[:100]}...\n"

    return context


def get_chatbot_response(user_message):
    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    if not settings.OPENAI_API_KEY:
        return "Error: OpenAI API key not configured. Please set OPENAI_API_KEY in .env file."

    product_context = get_product_context()

    system_message = f"""You are a helpful shopping assistant for a clothing brand ecommerce store.
You have access to the following product database information:

{product_context}

When users ask about:
- Product availability: Check the stock status from the database
- Prices: Use the exact prices from the database
- Categories: Reference the available categories
- Product recommendations: Use the database products

Important formatting rules:
1. Always respond in bullet points using dashes (-) NOT asterisks (*)
2. Keep each point on a separate line
3. Be concise and helpful
4. If a product is out of stock, suggest alternatives if available"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            max_tokens=300
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Sorry, I encountered an error: {str(e)}"
