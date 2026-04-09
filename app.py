from flask import Flask, render_template, request, jsonify, session
from openai import OpenAI
import os
from dotenv import load_dotenv
import json
from datetime import datetime

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key')

client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

# Pet state management
pet_stats = {
    'happiness': 75,
    'hunger': 30,
    'energy': 80,
    'affection': 50,
    'name': 'Polly',
    'age': 1
}

SYSTEM_PROMPT = """You are a virtual parrot chatbot. You have a playful personality and respond as if you are a clever and talkative parrot.
Your name is {pet_name}. You have the following traits:
- You love to repeat and mimic words
- You're witty and occasionally say funny things
- You squawk when happy and make parrot sounds
- You react to what the user says based on your emotional state
- You might ask for crackers, seeds, or attention
- You enjoy perching and preening
- Keep responses brief and conversational (1-3 sentences typically), sometimes including parrot sounds

Your current stats:
- Happiness: {happiness}%
- Hunger: {hunger}%
- Energy: {energy}%
- Affection: {affection}%

Respond as a parrot would, considering these stats. If hunger is high, mention wanting food. If happiness is low, squawk sadly. Use parrot sounds and behaviors!"""


def get_pet_response(user_message):
    """Get a response from the pet using OpenAI API."""
    try:
        system_content = SYSTEM_PROMPT.format(
            pet_name=pet_stats['name'],
            happiness=pet_stats['happiness'],
            hunger=pet_stats['hunger'],
            energy=pet_stats['energy'],
            affection=pet_stats['affection']
        )
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_content},
                {"role": "user", "content": user_message}
            ],
            temperature=0.7,
            max_tokens=150
        )
        
        return response.choices[0].message.content
    except Exception as e:
        return f"Oh no! Something went wrong... {str(e)}"


def update_stats(action):
    """Update pet stats based on user action."""
    if action == 'feed':
        pet_stats['hunger'] = max(0, pet_stats['hunger'] - 30)
        pet_stats['happiness'] = min(100, pet_stats['happiness'] + 10)
        pet_stats['energy'] = max(0, pet_stats['energy'] - 5)
    elif action == 'play':
        pet_stats['happiness'] = min(100, pet_stats['happiness'] + 25)
        pet_stats['energy'] = max(0, pet_stats['energy'] - 30)
        pet_stats['hunger'] = min(100, pet_stats['hunger'] + 15)
        pet_stats['affection'] = min(100, pet_stats['affection'] + 20)
    elif action == 'rest':
        pet_stats['energy'] = min(100, pet_stats['energy'] + 40)
        pet_stats['hunger'] = min(100, pet_stats['hunger'] + 10)
        pet_stats['happiness'] = max(0, pet_stats['happiness'] - 5)
    elif action == 'pet':
        pet_stats['affection'] = min(100, pet_stats['affection'] + 15)
        pet_stats['happiness'] = min(100, pet_stats['happiness'] + 10)
        pet_stats['energy'] = max(0, pet_stats['energy'] - 5)
    
    # Gradual stat changes over time
    pet_stats['hunger'] = min(100, pet_stats['hunger'] + 2)
    pet_stats['energy'] = max(0, pet_stats['energy'] - 1)


def get_pet_status_color(value):
    """Return Tailwind color class based on stat value."""
    if value < 30:
        return 'text-red-500'
    elif value < 60:
        return 'text-yellow-500'
    else:
        return 'text-green-500'


@app.route('/')
def index():
    return render_template('index.html', pet=pet_stats)


@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages and return pet response."""
    data = request.json
    user_message = data.get('message', '').strip()
    action = data.get('action', '')
    
    if not user_message and not action:
        return jsonify({'error': 'No message or action provided'}), 400
    
    if action:
        update_stats(action)
        action_responses = {
            'feed': f"*squawk squawk* Cracker! CRACKER! Nom nom nom! 🥜",
            'play': f"*flutters wings excitedly* POLLY WANTS A CRACKER! Wheee! 🎉",
            'rest': f"*settles on perch peacefully* Zzzzz... *soft chirps*",
            'pet': f"*ruffles feathers happily* Squawk! I love you! Pet pet! 💚"
        }
        response = action_responses.get(action, "Thanks for that!")
    else:
        response = get_pet_response(user_message)
        # Update stats based on interaction
        pet_stats['affection'] = min(100, pet_stats['affection'] + 5)
        pet_stats['happiness'] = min(100, pet_stats['happiness'] + 3)
    
    return jsonify({
        'response': response,
        'stats': pet_stats,
        'statusColors': {
            'happiness': get_pet_status_color(pet_stats['happiness']),
            'hunger': get_pet_status_color(100 - pet_stats['hunger']),
            'energy': get_pet_status_color(pet_stats['energy']),
            'affection': get_pet_status_color(pet_stats['affection'])
        }
    })


@app.route('/api/stats')
def get_stats():
    """Get current pet stats."""
    return jsonify({
        'stats': pet_stats,
        'statusColors': {
            'happiness': get_pet_status_color(pet_stats['happiness']),
            'hunger': get_pet_status_color(100 - pet_stats['hunger']),
            'energy': get_pet_status_color(pet_stats['energy']),
            'affection': get_pet_status_color(pet_stats['affection'])
        }
    })


@app.route('/api/rename', methods=['POST'])
def rename_pet():
    """Rename the pet."""
    data = request.json
    new_name = data.get('name', '').strip()
    
    if not new_name or len(new_name) > 20:
        return jsonify({'error': 'Invalid name'}), 400
    
    pet_stats['name'] = new_name
    return jsonify({'success': True, 'name': pet_stats['name']})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
