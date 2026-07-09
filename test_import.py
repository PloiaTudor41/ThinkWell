import sys, os
sys.path.append(r'C:\Users\Ploia Tudor\OneDrive\Desktop\Proiecte\ThinkWell')
try:
    from ai_assistant.gui.app import root
    print('Imported successfully')
except Exception as e:
    print('Error:', e)

