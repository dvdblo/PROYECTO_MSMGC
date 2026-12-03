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
    NAgents: 60
};

// Define the colors for each type of object
const carColor: Color = [0.1, 0.35, 0.9, 1];
const buildingColor: Color = [0.45, 0.45, 0.45, 1];
const roadColor: Color = [0.2, 0.2, 0.2, 1];
const redLightColor: Color = [0.9, 0.1, 0.1, 1];
const greenLightColor: Color = [0.1, 0.8, 0.2, 1];
const destinationColor: Color = [1, 0.8, 0.1, 1];



/* FUNCTIONS FOR THE INTERACTION WITH THE MESA SERVER */

/*
 * Initializes the agents model by sending a POST request to the agent server.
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
 * Retrieves the current positions of all agents from the agent server.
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
                result.positions.map((agent: any) => agent.id)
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
 * Retrieves the current positions and information of all static objects.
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
            for (const obstacle of result.positions) {

                const current_obstacle = obstacles.find(
                    (object3d) => object3d.id == obstacle.id
                );

                if (current_obstacle == undefined) {

                    // Select the color according to the object type
                    let objectColor: Color = buildingColor;

                    switch (obstacle.type) {
                        case "building":
                            objectColor = buildingColor;
                            break;

                        case "road":
                            objectColor = roadColor;
                            break;

                        case "traffic_light":
                            objectColor = obstacle.state
                                ? greenLightColor
                                : redLightColor;
                            break;

                        case "destination":
                            objectColor = destinationColor;
                            break;
                    }

                    const newObstacle = scene.duplicateObject(
                        name + obstacle.id,
                        name,
                        objectColor
                    );

                    newObstacle.id = obstacle.id;
                    newObstacle.setPosition(
                        obstacle.x,
                        obstacle.y,
                        obstacle.z
                    );

                    // Store the object type and additional information
                    (newObstacle as any).type = obstacle.type;
                    (newObstacle as any).direction = obstacle.direction;
                    (newObstacle as any).state = obstacle.state;

                    obstacles.push(newObstacle);
                    console.log("Created:", obstacle.type, obstacle.id);
                } else {

                    // Update information of existing objects
                    (current_obstacle as any).state = obstacle.state;
                    (current_obstacle as any).direction = obstacle.direction;

                    // Update traffic light color
                    if (obstacle.type == "traffic_light") {
                        current_obstacle.color = obstacle.state
                            ? greenLightColor
                            : redLightColor;
                    }
                }
            }
        }

    } catch (error) {
        console.log(error);
    }
}

/*
 * Updates the agent positions by sending a request to the agent server.
 */
export async function update(
    scene: Scene,
    name: string,
) {
    try {
        let response = await fetch(agent_server_uri + "update");

        if (response.ok) {
            await getAgents(scene, name);
            await getObstacles(scene, name);
        }

    } catch (error) {
        console.log(error);
    }
}
