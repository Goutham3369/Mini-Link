from flask import Flask, render_template, request, redirect
import sqlite3
import string
import random

app = Flask(__name__)

# --- DATABASE SETUP ---
def init_db():
    """Creates the database table with columns for the short code, original URL, and click count."""
    conn = sqlite3.connect('urls.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS links 
                 (short_code TEXT PRIMARY KEY, long_url TEXT, clicks INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()

# Initialize the DB when the app starts
init_db()

# --- HELPER FUNCTION ---
def generate_short_code():
    """Generates a random 6-character string."""
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(6))

# --- ROUTES ---

@app.route('/', methods=['GET', 'POST'])
def home():
    conn = sqlite3.connect('urls.db')
    conn.row_factory = sqlite3.Row # This allows us to access data by column name
    c = conn.cursor()

    if request.method == 'POST':
        original_url = request.form['long_url']
        
        # --- LOGIC TO PREVENT DUPLICATES ---
        # 1. Check if this URL is already in our database
        c.execute("SELECT short_code FROM links WHERE long_url=?", (original_url,))
        existing_data = c.fetchone()
        
        if existing_data:
            # If it exists, use the existing short code!
            short_code = existing_data['short_code']
        else:
            # If it's new, generate a code and save it
            short_code = generate_short_code()
            c.execute("INSERT INTO links (short_code, long_url) VALUES (?, ?)", 
                      (short_code, original_url))
            conn.commit()
        
        # Create the full link to show the user
        full_short_link = request.host_url + short_code
        
        # Fetch all links to display in the table
        c.execute("SELECT * FROM links")
        all_links = c.fetchall()
        conn.close()
        
        return render_template('index.html', short_url=full_short_link, links=all_links)
    
    # If it's a GET request (just viewing the page)
    c.execute("SELECT * FROM links")
    all_links = c.fetchall()
    conn.close()
    return render_template('index.html', links=all_links)

@app.route('/<short_code>')
def redirect_to_url(short_code):
    conn = sqlite3.connect('urls.db')
    c = conn.cursor()
    
    # Find the link
    c.execute("SELECT long_url, clicks FROM links WHERE short_code=?", (short_code,))
    result = c.fetchone()
    
    if result:
        long_url = result[0]
        current_clicks = result[1]
        
        # --- CLICK COUNTING LOGIC ---
        new_clicks = current_clicks + 1
        c.execute("UPDATE links SET clicks = ? WHERE short_code = ?", (new_clicks, short_code))
        conn.commit()
        conn.close()
        
        # Ensure URL has http/https so browser knows it's a website
        if not long_url.startswith(('http://', 'https://')):
            long_url = 'http://' + long_url
        return redirect(long_url)
    else:
        conn.close()
        return "<h1>Error 404: Link not found!</h1>"

if __name__ == '__main__':
    app.run(debug=True)