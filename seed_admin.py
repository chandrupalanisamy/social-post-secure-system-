"""
seed_admin.py – Run once to create the admin user.
Usage: python seed_admin.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from app import app, mysql, seed_admin

if __name__ == '__main__':
    with app.app_context():
        seed_admin()
        print("Done.")
