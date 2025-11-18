import re

# Read the file
with open('board/templates/board/tickets.html', 'r') as f:
    content = f.read()

# Remove dark mode CSS sections
content = re.sub(r'/\* Dark mode.*?\*/\n.*?\.dark .*?\{[^}]*\}', '', content, flags=re.DOTALL)

# Remove inline dark: classes (all variations)
content = re.sub(r'\s+dark:[a-z-]+[-a-z0-9]*', '', content)

# Remove darkMode variable from Alpine.js
content = content.replace('darkMode: false,', '')
content = content.replace(":class=\"{ 'dark': darkMode }\"", '')

# Remove dark mode toggle button
content = re.sub(r'<!-- Dark Mode Toggle -->.*?</button>', '', content, flags=re.DOTALL)

# Clean up multiple spaces
content = re.sub(r'  +', ' ', content)
content = re.sub(r'\n\n\n+', '\n\n', content)

# Write back
with open('board/templates/board/tickets.html', 'w') as f:
    f.write(content)

print("Dark mode removed successfully!")
