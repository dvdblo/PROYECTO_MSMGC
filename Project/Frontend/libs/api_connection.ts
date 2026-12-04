
/*
 * Functions to connect to an external API to get the coordinates of agents
 *
 * Gilberto Echeverria
 * 2026-09-04
 */

'use strict';

import { type Color } from '../libs/color.ts';
import { Object3DProgram } from './object3d_multi_shader';
import { Scene } from '../libs/scene_multi_shader.js';

// Define the agent server URI
const agent_server_uri = "http://localhost:8585/";

// Initialize arrays to store agents and obstacles
export const agents: Object3DProgram[] = [];
export const obstacles: Object3DProgram[] = [];

// Define the data object to send to the server
const initData = {
    NAgents: 10000
};

// Define the colors for each type of object
const carColor: Color = [0.1, 0.35, 0.9, 1];
const buildingColor: Color = [0.45, 0.45, 0.45, 1];
const roadColor: Color = [1, 1, 1, 1];
const redLightColor: Color = [0.9, 0.1, 0.1, 1];
const greenLightColor: Color = [0.1, 0.8, 0.2, 1];
const destinationColor: Color = [1, 0.8, 0.1, 1];

const monsterColor: Color = [1, 1, 1, 1];
const gingerbreadColor: Color = [1, 1, 1, 1];
const villageColor: Color = [1, 1, 1, 1];
const cabinColor: Color = [1, 1, 1, 1];

const buildingModels = [
    { name: "gingerbread", color: gingerbreadColor },
    { name: "village", color: villageColor },
    { name: "cabin", color: cabinColor },
];




/* FUNCTIONS FOR THE INTERACTION WITH THE MESA SERVER */

/*
 * Initializes the agents model by sending a POST request
 * to the agent server.
 */
export async function initAgentsModel() {

    try {

        let response = await fetch(agent_server_uri + "init", {
            method: 'POST',
            headers: { 'Content-Type':'application/json' },
            body: JSON.stringify(initData)
        });

        if (response.ok) {

            let result = await response.json();

            console.log(result.message);
        }

    } catch (error) {

        console.log(error);
    }
}


/*
 * Retrieves the current positions of all agents
 * from the agent server.
 */
export async function getAgents(
    scene: Scene,
    name: string,
) {

    console.log("Executing getAgents...");

    try {

        let response = await fetch(agent_server_uri + "getAgents");

        if (response.ok) {

            let result = await response.json();

            // Store the IDs of all agents currently in the backend
            const activeAgentIds = new Set(
                result.positions.map((agent: any) => String(agent.id))
            );
            console.log("Agents received:", result.positions.length);
            // Create or update agents
            for (const agent of result.positions) {
                const current_agent = agents.find(
                    (object3d) => object3d.id == agent.id
                );

                if (current_agent == undefined) {
                    // Create a new 3D object
                    const newAgent = scene.duplicateObject(
                        name + agent.id,
                        name,
                        carColor
                    );

                    newAgent.id = agent.id;

                    newAgent.setPosition(
                        agent.x,
                        agent.y,
                        agent.z
                    );

                    // Store the model used by this agent.
                    // This is necessary because prepareObject()
                    // selects the geometry using modelName.
                    (newAgent as any).modelName = name;

                    newAgent['oldPosArray'] = newAgent.posArray;

                    agents.push(newAgent);
                    console.log("Created car:", agent.id);
                } else {
                    // Update the position of an existing agent. Set the initial and target positions for the animation
                    (current_agent as any).startPos = Array.from(
                        current_agent.posArray
                    );
                    (current_agent as any).targetPos = [
                        agent.x,
                        agent.y,
                        agent.z
                    ];
                    // Reset the animation progress
                    (current_agent as any).animationElapsed = 0;
                }
            }
            // Remove agents that no longer exist in the backend
            for (let i = agents.length - 1; i >= 0; i--) {
                const current_agent = agents[i];
                if (!activeAgentIds.has(String(current_agent.id))) {
                    console.log("Removing car:", current_agent.id);

                    // Remove the object from the WebGL scene
                    scene.removeObject(name + current_agent.id);

                    // Remove the object from the frontend array
                    agents.splice(i, 1);
                }
            }
            console.log("Total agents in frontend:", agents.length);
        }

    } catch (error) {

        console.log(error);
    }
}


/*
 * Retrieves the current positions and information
 * of all static objects.
 */
export async function getObstacles(
    scene: Scene,
    name: string,
) {

    console.log("Executing getObstacles...");

    try {

        let response = await fetch(agent_server_uri + "getObstacles");

        if (response.ok) {

            let result = await response.json();

            console.log("Static objects received:", result.positions);
            console.log("Number of static objects:", result.positions.length);

            console.log("Obstáculos recibidos:", result.positions.length);

            for (const obstacle of result.positions) {

                // Identify an obstacle using both its server ID
                // and its type.
                const current_obstacle = obstacles.find(
                    (object3d) =>
                        (object3d as any).serverId == obstacle.id &&
                        (object3d as any).type == obstacle.type
                );

                if (current_obstacle == undefined) {

                    // Select the model and color according
                    // to the object type.
                    let objectModel = name;
                    let objectColor: Color = buildingColor;

                    switch (obstacle.type) {

                        case "building": {

                            const selectedModel = buildingModels[
                                Math.floor(
                                    Math.random() * buildingModels.length
                                )
                            ];

                            objectModel = selectedModel.name;
                            objectColor = selectedModel.color;

                            break;
                        }

                        case "road":

                            objectModel = "road";
                            objectColor = roadColor;

                            break;

                        case "traffic_light":

                            objectModel = "monster";

                            objectColor = obstacle.state
                                ? greenLightColor
                                : redLightColor;

                            break;

                        case "destination":

                            objectModel = "cube";
                            objectColor = destinationColor;

                            break;
                    }

                    const newObstacle = scene.duplicateObject(
                        name + obstacle.id,
                        objectModel,
                        objectColor
                    );

                    newObstacle.id = String(obstacle.id);

                    newObstacle.setPosition(
                        obstacle.x,
                        obstacle.y,
                        obstacle.z
                    );

                    // Store the server ID and object information.
                    (newObstacle as any).serverId = obstacle.id;
                    (newObstacle as any).type = obstacle.type;
                    (newObstacle as any).direction = obstacle.direction;
                    (newObstacle as any).state = obstacle.state;
                    (newObstacle as any).modelName = objectModel;

                    obstacles.push(newObstacle);

                    console.log(
                        "Created:",
                        obstacle.type,
                        obstacle.id
                    );

                } else {

                    // Update information of existing objects.
                    (current_obstacle as any).state = obstacle.state;
                    (current_obstacle as any).direction = obstacle.direction;

                    // Update traffic light color.
                    if (obstacle.type == "traffic_light") {

                        current_obstacle.color = obstacle.state
                            ? greenLightColor
                            : redLightColor;
                    }
                }
            }
            console.log("Obstáculos guardados:", obstacles.length);

            console.table(obstacles.map(obstacle => ({
                id: obstacle.id,
                x: obstacle.posArray[0],
                y: obstacle.posArray[1],
                z: obstacle.posArray[2],
                modelName: obstacle.modelName
            })));
        }

    } catch (error) {

        console.log(error);
    }
}


/*
 * Updates the agent positions by sending a request
 * to the agent server.
 */
export async function update(scene: Scene) {

    try {

        let response = await fetch(agent_server_uri + "update");

        if (response.ok) {

            await getAgents(scene, 'sleigh');

            await getObstacles(scene, 'cube');
        }

    } catch (error) {

        console.log(error);
    }
}
