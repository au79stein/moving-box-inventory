#!/usr/bin/env python

import sqlite3
from datetime import datetime
from typing import List, Optional

class BoxInventory:
    def __init__(self, db_path: str = "box_inventory.db"):
        """Initialize the box inventory system with SQLite database."""
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.create_tables()
    
    def create_tables(self):
        """Create the necessary database tables if they don't exist."""
        cursor = self.conn.cursor()
        
        # Boxes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS boxes (
                box_number INTEGER PRIMARY KEY,
                room TEXT NOT NULL,
                description TEXT,
                date_packed TEXT NOT NULL
            )
        ''')
        
        # Box items table (one-to-many relationship with boxes)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS box_items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                box_number INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                FOREIGN KEY (box_number) REFERENCES boxes (box_number)
            )
        ''')
        
        self.conn.commit()
    
    def add_box(self, box_number: int, room: str, description: str, items: List[str]) -> bool:
        """Add a new box with its contents to the inventory."""
        cursor = self.conn.cursor()
        
        try:
            # Check if box number already exists
            cursor.execute("SELECT box_number FROM boxes WHERE box_number = ?", (box_number,))
            if cursor.fetchone():
                print(f"Error: Box number {box_number} already exists!")
                return False
            
            # Insert box
            date_packed = datetime.now().isoformat()
            cursor.execute('''
                INSERT INTO boxes (box_number, room, description, date_packed)
                VALUES (?, ?, ?, ?)
            ''', (box_number, room, description, date_packed))
            
            # Insert items
            for item in items:
                if item.strip():  # Only add non-empty items
                    cursor.execute('''
                        INSERT INTO box_items (box_number, item_name)
                        VALUES (?, ?)
                    ''', (box_number, item.strip()))
            
            self.conn.commit()
            print(f"✓ Box #{box_number} added successfully!")
            return True
            
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            self.conn.rollback()
            return False
    
    def view_box(self, box_number: int):
        """Display details of a specific box."""
        cursor = self.conn.cursor()
        
        # Get box details
        cursor.execute('''
            SELECT box_number, room, description, date_packed
            FROM boxes WHERE box_number = ?
        ''', (box_number,))
        
        box = cursor.fetchone()
        if not box:
            print(f"Box #{box_number} not found.")
            return
        
        # Get items
        cursor.execute('''
            SELECT item_name FROM box_items WHERE box_number = ?
        ''', (box_number,))
        items = cursor.fetchall()
        
        # Display
        print(f"\n{'='*50}")
        print(f"Box #{box[0]}")
        print(f"{'='*50}")
        print(f"Room: {box[1]}")
        print(f"Description: {box[2]}")
        print(f"Date Packed: {box[3][:10]}")
        print(f"\nContents:")
        for idx, item in enumerate(items, 1):
            print(f"  {idx}. {item[0]}")
        print(f"{'='*50}\n")
    
    def list_all_boxes(self):
        """List all boxes in the inventory."""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT box_number, room, description FROM boxes
            ORDER BY box_number
        ''')
        boxes = cursor.fetchall()
        
        if not boxes:
            print("No boxes in inventory yet.")
            return
        
        print(f"\n{'Box #':<8} {'Room':<20} {'Description'}")
        print("-" * 60)
        for box in boxes:
            desc = box[2][:30] + "..." if len(box[2]) > 30 else box[2]
            print(f"{box[0]:<8} {box[1]:<20} {desc}")
        print()
    
    def search_items(self, search_term: str):
        """Search for boxes containing a specific item."""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT DISTINCT b.box_number, b.room, bi.item_name
            FROM boxes b
            JOIN box_items bi ON b.box_number = bi.box_number
            WHERE bi.item_name LIKE ?
            ORDER BY b.box_number
        ''', (f'%{search_term}%',))
        
        results = cursor.fetchall()
        if not results:
            print(f"No items found matching '{search_term}'")
            return
        
        print(f"\nBoxes containing '{search_term}':")
        print(f"{'Box #':<8} {'Room':<20} {'Item'}")
        print("-" * 60)
        for result in results:
            print(f"{result[0]:<8} {result[1]:<20} {result[2]}")
        print()
    
    def close(self):
        """Close the database connection."""
        self.conn.close()


def main():
    """Main program loop with menu interface."""
    inventory = BoxInventory()
    
    print("\n" + "="*50)
    print("  MOVING BOX INVENTORY MANAGER")
    print("="*50)
    
    while True:
        print("\nMenu:")
        print("1. Add a new box")
        print("2. View box details")
        print("3. List all boxes")
        print("4. Search for items")
        print("5. Exit")
        
        choice = input("\nEnter your choice (1-5): ").strip()
        
        if choice == '1':
            # Add new box
            try:
                box_num = int(input("\nBox number: "))
                room = input("Room (e.g., Kitchen, Bedroom): ").strip()
                description = input("Description: ").strip()
                
                print("\nEnter items (one per line, empty line to finish):")
                items = []
                while True:
                    item = input("  - ").strip()
                    if not item:
                        break
                    items.append(item)
                
                if items:
                    inventory.add_box(box_num, room, description, items)
                else:
                    print("No items entered. Box not added.")
                    
            except ValueError:
                print("Invalid box number. Please enter a number.")
        
        elif choice == '2':
            # View box
            try:
                box_num = int(input("\nEnter box number: "))
                inventory.view_box(box_num)
            except ValueError:
                print("Invalid box number.")
        
        elif choice == '3':
            # List all boxes
            inventory.list_all_boxes()
        
        elif choice == '4':
            # Search
            search_term = input("\nSearch for item: ").strip()
            if search_term:
                inventory.search_items(search_term)
        
        elif choice == '5':
            # Exit
            print("\nClosing inventory system. Good luck with your move!")
            inventory.close()
            break
        
        else:
            print("Invalid choice. Please enter 1-5.")


if __name__ == "__main__":
    main()
