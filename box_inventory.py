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
                box_type TEXT,
                box_size TEXT,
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
        
        # Migration: Add box_type and box_size columns if they don't exist
        # Check if box_type column exists
        cursor.execute("PRAGMA table_info(boxes)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'box_type' not in columns:
            print("Migrating database: Adding box_type column...")
            cursor.execute("ALTER TABLE boxes ADD COLUMN box_type TEXT")
        
        if 'box_size' not in columns:
            print("Migrating database: Adding box_size column...")
            cursor.execute("ALTER TABLE boxes ADD COLUMN box_size TEXT")
        
        self.conn.commit()
    
    def add_box(self, box_number: int, room: str, description: str, items: List[str], 
                box_type: str = None, box_size: str = None) -> bool:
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
                INSERT INTO boxes (box_number, room, description, box_type, box_size, date_packed)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (box_number, room, description, box_type, box_size, date_packed))
            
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
    
    def update_description(self, box_number: int, new_description: str) -> bool:
        """Update the description of an existing box."""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute("SELECT box_number FROM boxes WHERE box_number = ?", (box_number,))
            if not cursor.fetchone():
                print(f"Error: Box #{box_number} not found!")
                return False
            
            cursor.execute('''
                UPDATE boxes SET description = ? WHERE box_number = ?
            ''', (new_description, box_number))
            
            self.conn.commit()
            print(f"✓ Description updated for Box #{box_number}")
            return True
            
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            self.conn.rollback()
            return False
    
    def update_box_type_size(self, box_number: int, box_type: str = None, box_size: str = None) -> bool:
        """Update the type and/or size of an existing box."""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute("SELECT box_number FROM boxes WHERE box_number = ?", (box_number,))
            if not cursor.fetchone():
                print(f"Error: Box #{box_number} not found!")
                return False
            
            if box_type is not None:
                cursor.execute('''
                    UPDATE boxes SET box_type = ? WHERE box_number = ?
                ''', (box_type, box_number))
            
            if box_size is not None:
                cursor.execute('''
                    UPDATE boxes SET box_size = ? WHERE box_number = ?
                ''', (box_size, box_number))
            
            self.conn.commit()
            print(f"✓ Box type/size updated for Box #{box_number}")
            return True
            
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            self.conn.rollback()
            return False
    
    def add_items_to_box(self, box_number: int, items: List[str]) -> bool:
        """Add additional items to an existing box."""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute("SELECT box_number FROM boxes WHERE box_number = ?", (box_number,))
            if not cursor.fetchone():
                print(f"Error: Box #{box_number} not found!")
                return False
            
            added_count = 0
            for item in items:
                if item.strip():
                    cursor.execute('''
                        INSERT INTO box_items (box_number, item_name)
                        VALUES (?, ?)
                    ''', (box_number, item.strip()))
                    added_count += 1
            
            self.conn.commit()
            print(f"✓ Added {added_count} item(s) to Box #{box_number}")
            return True
            
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            self.conn.rollback()
            return False
    
    def remove_item_from_box(self, box_number: int, item_id: int) -> bool:
        """Remove a specific item from a box."""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute('''
                DELETE FROM box_items 
                WHERE item_id = ? AND box_number = ?
            ''', (item_id, box_number))
            
            if cursor.rowcount == 0:
                print(f"Error: Item not found in Box #{box_number}")
                return False
            
            self.conn.commit()
            print(f"✓ Item removed from Box #{box_number}")
            return True
            
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            self.conn.rollback()
            return False
    
    def renumber_box(self, old_number: int, new_number: int) -> bool:
        """Change the number of an existing box."""
        cursor = self.conn.cursor()
        
        try:
            # Check if old box exists
            cursor.execute("SELECT box_number FROM boxes WHERE box_number = ?", (old_number,))
            if not cursor.fetchone():
                print(f"Error: Box #{old_number} not found!")
                return False
            
            # Check if new number is already taken
            cursor.execute("SELECT box_number FROM boxes WHERE box_number = ?", (new_number,))
            if cursor.fetchone():
                print(f"Error: Box #{new_number} already exists!")
                return False
            
            # Update box number in boxes table
            cursor.execute('''
                UPDATE boxes SET box_number = ? WHERE box_number = ?
            ''', (new_number, old_number))
            
            # Update box number in box_items table
            cursor.execute('''
                UPDATE box_items SET box_number = ? WHERE box_number = ?
            ''', (new_number, old_number))
            
            self.conn.commit()
            print(f"✓ Box #{old_number} renumbered to #{new_number}")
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
            SELECT box_number, room, description, box_type, box_size, date_packed
            FROM boxes WHERE box_number = ?
        ''', (box_number,))
        
        box = cursor.fetchone()
        if not box:
            print(f"Box #{box_number} not found.")
            return
        
        # Get items with their IDs
        cursor.execute('''
            SELECT item_id, item_name FROM box_items WHERE box_number = ?
        ''', (box_number,))
        items = cursor.fetchall()
        
        # Display
        print(f"\n{'='*50}")
        print(f"Box #{box[0]}")
        print(f"{'='*50}")
        print(f"Room: {box[1]}")
        print(f"Description: {box[2]}")
        if box[3]:
            print(f"Type: {box[3]}")
        if box[4]:
            print(f"Size: {box[4]}")
        print(f"Date Packed: {box[5][:10]}")
        print(f"\nContents:")
        if items:
            for item in items:
                print(f"  [{item[0]}] {item[1]}")
        else:
            print("  (no items)")
        print(f"{'='*50}\n")
    
    def list_all_boxes(self):
        """List all boxes in the inventory with count."""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT box_number, room, description, box_type, box_size FROM boxes
            ORDER BY box_number
        ''')
        boxes = cursor.fetchall()
        
        if not boxes:
            print("\nNo boxes in inventory yet.")
            return
        
        print(f"\n{'Box #':<8} {'Room':<15} {'Type':<20} {'Size':<10} {'Description'}")
        print("-" * 80)
        for box in boxes:
            desc = box[2][:20] + "..." if len(box[2]) > 20 else box[2]
            box_type_display = box[3] if box[3] else "-"
            box_size_display = box[4] if box[4] else "-"
            print(f"{box[0]:<8} {box[1]:<15} {box_type_display:<20} {box_size_display:<10} {desc}")
        
        print("-" * 80)
        print(f"Total boxes: {len(boxes)}\n")
    
    def generate_full_inventory(self):
        """Generate a complete inventory/manifest of all boxes and contents."""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT box_number, room, description, box_type, box_size, date_packed
            FROM boxes
            ORDER BY box_number
        ''')
        boxes = cursor.fetchall()
        
        if not boxes:
            print("\nNo boxes in inventory yet.")
            return
        
        print("\n" + "="*80)
        print("COMPLETE INVENTORY MANIFEST")
        print("="*80)
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total Boxes: {len(boxes)}")
        print("="*80)
        
        for box in boxes:
            # Get items for this box
            cursor.execute('''
                SELECT item_name FROM box_items WHERE box_number = ?
                ORDER BY item_id
            ''', (box[0],))
            items = cursor.fetchall()
            
            print(f"\nBOX #{box[0]}")
            print(f"  Room: {box[1]}")
            if box[3]:
                print(f"  Type: {box[3]}")
            if box[4]:
                print(f"  Size: {box[4]}")
            print(f"  Description: {box[2]}")
            print(f"  Date Packed: {box[5][:10]}")
            print(f"  Contents ({len(items)} items):")
            if items:
                for idx, item in enumerate(items, 1):
                    print(f"    {idx}. {item[0]}")
            else:
                print("    (no items listed)")
            print("-" * 80)
        
        print(f"\nEnd of Inventory - Total Boxes: {len(boxes)}\n")
    
    def generate_summary_by_room(self):
        """Generate a summary report grouped by room."""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT room, COUNT(*) as box_count
            FROM boxes
            GROUP BY room
            ORDER BY room
        ''')
        room_summary = cursor.fetchall()
        
        if not room_summary:
            print("\nNo boxes in inventory yet.")
            return
        
        print("\n" + "="*60)
        print("BOXES BY ROOM SUMMARY")
        print("="*60)
        
        total_boxes = 0
        print(f"{'Room':<30} {'Box Count':<10}")
        print("-" * 60)
        for room, count in room_summary:
            print(f"{room:<30} {count:<10}")
            total_boxes += count
        
        print("-" * 60)
        print(f"{'TOTAL':<30} {total_boxes:<10}")
        print("="*60 + "\n")
    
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
    
    def list_boxes_by_room(self, room_search: str):
        """List all boxes for a specific room (supports partial matching)."""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT box_number, room, description
            FROM boxes
            WHERE room LIKE ?
            ORDER BY box_number
        ''', (f'%{room_search}%',))
        
        results = cursor.fetchall()
        if not results:
            print(f"No boxes found for room matching '{room_search}'")
            return
        
        print(f"\nBoxes for room matching '{room_search}':")
        print(f"{'Box #':<8} {'Room':<20} {'Description'}")
        print("-" * 60)
        for result in results:
            desc = result[2][:30] + "..." if len(result[2]) > 30 else result[2]
            print(f"{result[0]:<8} {result[1]:<20} {desc}")
        print()
    
    def search_by_type_or_size(self, box_type: str = None, box_size: str = None):
        """Search for boxes by type and/or size (supports partial matching)."""
        cursor = self.conn.cursor()
        
        conditions = []
        params = []
        
        if box_type:
            conditions.append("box_type LIKE ?")
            params.append(f'%{box_type}%')
        
        if box_size:
            conditions.append("box_size LIKE ?")
            params.append(f'%{box_size}%')
        
        if not conditions:
            print("Please specify at least box type or size to search.")
            return
        
        where_clause = " AND ".join(conditions)
        query = f'''
            SELECT box_number, room, box_type, box_size, description
            FROM boxes
            WHERE {where_clause}
            ORDER BY box_number
        '''
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        if not results:
            search_terms = []
            if box_type:
                search_terms.append(f"type '{box_type}'")
            if box_size:
                search_terms.append(f"size '{box_size}'")
            print(f"No boxes found matching {' and '.join(search_terms)}")
            return
        
        search_desc = []
        if box_type:
            search_desc.append(f"type '{box_type}'")
        if box_size:
            search_desc.append(f"size '{box_size}'")
        
        print(f"\nBoxes matching {' and '.join(search_desc)}:")
        print(f"{'Box #':<8} {'Room':<15} {'Type':<20} {'Size':<10} {'Description'}")
        print("-" * 80)
        for result in results:
            desc = result[4][:20] + "..." if len(result[4]) > 20 else result[4]
            box_type_display = result[2] if result[2] else "(none)"
            box_size_display = result[3] if result[3] else "(none)"
            print(f"{result[0]:<8} {result[1]:<15} {box_type_display:<20} {box_size_display:<10} {desc}")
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
        print("\n" + "="*50)
        print("Menu:")
        print("="*50)
        print("BOX MANAGEMENT")
        print("  1. Add a new box")
        print("  2. View box details")
        print("  3. Edit box description")
        print("  4. Edit box type/size")
        print()
        print("ITEM MANAGEMENT")
        print("  5. Add items to box")
        print("  6. Remove item from box")
        print()
        print("BOX OPERATIONS")
        print("  7. Renumber a box")
        print()
        print("SEARCH & LISTS")
        print("  10. List all boxes")
        print("  11. List boxes by room")
        print("  12. Search for items")
        print("  13. Search by box type/size")
        print()
        print("REPORTS")
        print("  20. Full inventory manifest")
        print("  21. Summary by room")
        print()
        print("  99. Exit")
        print("="*50)
        
        choice = input("\nEnter your choice: ").strip()
        
        if choice == '1':
            # Add new box
            try:
                box_num = int(input("\nBox number: "))
                room = input("Room (e.g., Kitchen, Bedroom): ").strip()
                description = input("Description: ").strip()
                
                # Optional box type and size
                box_type = input("Box type (e.g., U-Haul Medium, Home Depot Large) [optional]: ").strip()
                box_type = box_type if box_type else None
                
                box_size = input("Box size (e.g., Small, Medium, Large) [optional]: ").strip()
                box_size = box_size if box_size else None
                
                print("\nEnter items (one per line, empty line to finish):")
                items = []
                while True:
                    item = input("  - ").strip()
                    if not item:
                        break
                    items.append(item)
                
                if items:
                    inventory.add_box(box_num, room, description, items, box_type, box_size)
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
            # Edit description
            try:
                box_num = int(input("\nEnter box number: "))
                new_desc = input("New description: ").strip()
                inventory.update_description(box_num, new_desc)
            except ValueError:
                print("Invalid box number.")
        
        elif choice == '4':
            # Edit box type/size
            try:
                box_num = int(input("\nEnter box number: "))
                box_type = input("New box type (leave empty to skip): ").strip()
                box_type = box_type if box_type else None
                box_size = input("New box size (leave empty to skip): ").strip()
                box_size = box_size if box_size else None
                
                if box_type or box_size:
                    inventory.update_box_type_size(box_num, box_type, box_size)
                else:
                    print("No changes made.")
            except ValueError:
                print("Invalid box number.")
        
        elif choice == '5':
            # Add items to existing box
            try:
                box_num = int(input("\nEnter box number: "))
                print("\nEnter items to add (one per line, empty line to finish):")
                items = []
                while True:
                    item = input("  - ").strip()
                    if not item:
                        break
                    items.append(item)
                
                if items:
                    inventory.add_items_to_box(box_num, items)
                else:
                    print("No items entered.")
            except ValueError:
                print("Invalid box number.")
        
        elif choice == '6':
            # Remove item from box
            try:
                box_num = int(input("\nEnter box number: "))
                inventory.view_box(box_num)
                item_id = int(input("Enter item ID to remove (number in brackets): "))
                inventory.remove_item_from_box(box_num, item_id)
            except ValueError:
                print("Invalid input.")
        
        elif choice == '7':
            # Renumber box
            try:
                old_num = int(input("\nEnter current box number: "))
                new_num = int(input("Enter new box number: "))
                inventory.renumber_box(old_num, new_num)
            except ValueError:
                print("Invalid box number.")
        
        elif choice == '10':
            # List all boxes
            inventory.list_all_boxes()
        
        elif choice == '11':
            # List boxes by room
            room_search = input("\nSearch for room (partial match, e.g., 'bedroom'): ").strip()
            if room_search:
                inventory.list_boxes_by_room(room_search)
        
        elif choice == '12':
            # Search for items
            search_term = input("\nSearch for item: ").strip()
            if search_term:
                inventory.search_items(search_term)
        
        elif choice == '13':
            # Search by box type/size
            box_type = input("\nSearch by box type (leave empty to skip): ").strip()
            box_type = box_type if box_type else None
            box_size = input("Search by box size (leave empty to skip): ").strip()
            box_size = box_size if box_size else None
            
            if box_type or box_size:
                inventory.search_by_type_or_size(box_type, box_size)
            else:
                print("No search criteria provided.")
        
        elif choice == '20':
            # Full inventory manifest
            inventory.generate_full_inventory()
        
        elif choice == '21':
            # Summary by room
            inventory.generate_summary_by_room()
        
        elif choice == '99':
            # Exit
            print("\nClosing inventory system. Good luck with your move!")
            inventory.close()
            break
        
        else:
            print("Invalid choice. Please select a valid menu option.")


if __name__ == "__main__":
    main()
