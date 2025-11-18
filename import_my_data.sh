#!/bin/bash
# Interactive script to import your real Trello data

cd /home/venkat/trello/trello_viewer
source venv/bin/activate

echo "=========================================="
echo "Import Real Trello Data"
echo "=========================================="
echo ""
echo "Please choose your import method:"
echo ""
echo "1) Import from JSON file (RECOMMENDED)"
echo "2) Scrape with cookie"
echo "3) Exit"
echo ""
read -p "Enter choice (1, 2, or 3): " choice

case $choice in
    1)
        echo ""
        echo "JSON Import Method"
        echo "===================="
        echo ""
        echo "First, export your Trello board:"
        echo "  1. Open your board in browser"
        echo "  2. Menu → More → Print and Export → Export as JSON"
        echo "  3. Save the file"
        echo ""
        echo "Common locations:"
        echo "  - /home/venkat/Downloads/engineering-requests.json"
        echo "  - /home/venkat/Downloads/board.json"
        echo ""
        read -p "Enter the full path to your JSON file: " json_file

        if [ -f "$json_file" ]; then
            echo ""
            echo "Found file: $json_file"
            echo "File size: $(du -h "$json_file" | cut -f1)"
            echo ""
            read -p "Clear existing data before import? (y/n): " clear_data

            if [ "$clear_data" = "y" ] || [ "$clear_data" = "Y" ]; then
                echo ""
                echo "Importing with --clear flag..."
                python manage.py import_trello --file="$json_file" --clear
            else
                echo ""
                echo "Importing without clearing..."
                python manage.py import_trello --file="$json_file"
            fi

            echo ""
            echo "=========================================="
            echo "Import Complete!"
            echo "=========================================="
            echo ""
            echo "Start the server with:"
            echo "  python manage.py runserver"
            echo ""
            echo "Then open: http://localhost:8000/"
            echo ""
        else
            echo ""
            echo "ERROR: File not found: $json_file"
            echo ""
            echo "Please check the path and try again."
            echo ""
            echo "To find JSON files, run:"
            echo "  find /home/venkat -name '*.json' -type f | grep -i trello"
        fi
        ;;

    2)
        echo ""
        echo "HTML Scraping Method"
        echo "===================="
        echo ""
        echo "Step 1: Get your Trello cookie"
        echo "  1. Open your board in Chrome/Firefox"
        echo "  2. Press F12 (Developer Tools)"
        echo "  3. Go to Application → Cookies → https://trello.com"
        echo "  4. Find 'token' or 'cloud.session.token'"
        echo "  5. Copy the Value"
        echo ""
        read -p "Paste your cookie value: " cookie_value

        echo ""
        echo "Step 2: Get your board URL"
        echo "  Example: https://trello.com/b/abc123/engineering-requests"
        echo ""
        read -p "Paste your board URL: " board_url

        echo ""
        read -p "Clear existing data before import? (y/n): " clear_data

        if [ "$clear_data" = "y" ] || [ "$clear_data" = "Y" ]; then
            echo ""
            echo "Scraping with --clear flag..."
            python manage.py scrape_trello --cookie="$cookie_value" --board-url="$board_url" --clear
        else
            echo ""
            echo "Scraping without clearing..."
            python manage.py scrape_trello --cookie="$cookie_value" --board-url="$board_url"
        fi

        echo ""
        echo "=========================================="
        echo "Scraping Complete!"
        echo "=========================================="
        echo ""
        echo "Start the server with:"
        echo "  python manage.py runserver"
        echo ""
        echo "Then open: http://localhost:8000/"
        echo ""
        ;;

    3)
        echo "Exiting..."
        exit 0
        ;;

    *)
        echo "Invalid choice. Exiting..."
        exit 1
        ;;
esac
