# TC2008B. Sistemas Multiagentes y Gráficas Computacionales
# Python flask server to interact with webGL.
# Octavio Navarro. 2024

import os

from flask import Flask, request, jsonify
from flask_cors import CORS, cross_origin
#from randomAgents.model import RandomModel
#from randomAgents.agent import RandomAgent, ObstacleAgent
from Ciudad_agents.model import CityModel
from Ciudad_agents.agent import Car, Obstacle, Traffic_Light, Destination, Road

# Size of the board:
number_agents = 40
randomModel = None
currentStep = 0

# This application will be used to interact with WebGL
app = Flask("Traffic example")
cors = CORS(app, resources={
    r"/*": {
        "origins": ["http://localhost:5173"]
    }
})

# This route will be used to send the parameters of the simulation to the server.
# The server expects a POST request with the parameters in a JSON.
@app.route('/init', methods=['GET', 'POST'])
@cross_origin()
def initModel():
    global currentStep, randomModel, number_agents

    if request.method == 'POST':
        try:
            number_agents = int(request.json.get('NAgents'))
            currentStep = 0
            print(f"Cantidad de agentes recibida: {number_agents}")

        except Exception as e:
            print(e)
            return jsonify({"message": "Error initializing the model"}), 500

    print(f"Model parameters:{number_agents}")

    # Create the model using the parameters sent by the application
    #randomModel = RandomModel(number_agents, width, height)
    randomModel = CityModel(number_agents)

    # Return a message saying that the model was created successfully
    return jsonify({
        "message": f"Parameters received, model initiated.\nSize: {randomModel.width}x{randomModel.height}"
    })


# This route will be used to get the positions of the cars
@app.route('/getAgents', methods=['GET'])
@cross_origin()
def getAgents():
    global randomModel
    try:
        agentCells = randomModel.grid.all_cells.select(
            lambda cell: any(isinstance(obj, Car) for obj in cell.agents)
        ).cells

        agents = [
            (cell.coordinate, agent)
            for cell in agentCells
            for agent in cell.agents
            if isinstance(agent, Car)
        ]

        agentPositions = [
            {
                "id": str(a.unique_id),
                "x": coordinate[0],
                "y": 1,
                "z": coordinate[1]
            }
            for (coordinate, a) in agents
        ]

        print("Positions sent to frontend:", len(agentPositions))
        print("Data sent:", agentPositions)

        return jsonify({'positions': agentPositions})

    except Exception as e:
        print(e)
        return jsonify({"message": "Error with the agent positions"}), 500

# This route will be used to get the positions of the obstacles
@app.route('/getObstacles', methods=['GET'])
@cross_origin()
def getObstacles():
    global randomModel
    try:
        obstaclePositions = []

        for cell in randomModel.grid.all_cells:
            for agent in cell.agents:

                if isinstance(agent, Obstacle):
                    obstaclePositions.append({
                        "id": str(agent.unique_id),
                        "x": cell.coordinate[0],
                        "y": 1,
                        "z": cell.coordinate[1],
                        "type": "building"
                    })

                elif isinstance(agent, Road):
                    obstaclePositions.append({
                        "id": str(agent.unique_id),
                        "x": cell.coordinate[0],
                        "y": 1,
                        "z": cell.coordinate[1],
                        "type": "road",
                        "direction": agent.direction
                    })

                elif isinstance(agent, Traffic_Light):
                    obstaclePositions.append({
                        "id": str(agent.unique_id),
                        "x": cell.coordinate[0],
                        "y": 1,
                        "z": cell.coordinate[1],
                        "type": "traffic_light",
                        "state": agent.state
                    })

                elif isinstance(agent, Destination):
                    obstaclePositions.append({
                        "id": str(agent.unique_id),
                        "x": cell.coordinate[0],
                        "y": 1,
                        "z": cell.coordinate[1],
                        "type": "destination"
                    })

        return jsonify({'positions': obstaclePositions})

    except Exception as e:
        print(e)
        return jsonify({"message": "Error with the obstacle positions"}), 500

# This route will be used to update the model
@app.route('/update', methods=['GET'])
@cross_origin()
def updateModel():
    global currentStep, randomModel
    try:
        # Check if the model has been initialized
        if randomModel is None:
            return jsonify({"message": "The model has not been initialized."}), 400

        # Advance the model
        randomModel.step()
        currentStep += 1

        return jsonify({
            "message": f"Model updated to step {currentStep}.",
            "currentStep": currentStep
        })

    except Exception as e:
        print(e)
        return jsonify({"message": "Error during step."}), 500


if __name__ == '__main__':
    # Run the Flask server in port 8585
    host = os.environ.get("FLASK_HOST", "localhost")
    port = int(os.environ.get("FLASK_PORT", "8585"))
    debug = os.environ.get("FLASK_DEBUG", "true").lower() in ("1", "true", "yes")

    app.run(host=host, port=port, debug=debug)