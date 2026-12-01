/*
 * Drawing multiple objects to represent the agents from the Python server
 * Using the custom Object3D class.
 *
 * The scene shows colored cubes.
 *
 * Requires running the server from the TC2008B repo:
 * TC2008B/BaseProject/Backend/agents_server.py
 *
 * Gilberto Echeverria
 * 2026-09-04
 */


'use strict';

import * as twgl from 'twgl-base.js';
import GUI from 'lil-gui';
import { M4, V3, type Mat4, type Vec3 } from '../libs/3d-lib';
import { Scene } from '../libs/scene_multi_shader.js';
import { randomColor } from '../libs/color.ts';
import { Object3DProgram } from '../libs/object3d_multi_shader.ts';
import { Camera3D } from '../libs/camera3d.ts';
import { cubeFaceColors } from '../libs/shapes.ts';
import { ObjLoader, type ObjArrays } from '../libs/obj_loader.js';
import trineo from './../assets/sleigh-obj/sleigh.obj?raw';
import trineoMtl from './../assets/sleigh-obj/sleigh.mtl?raw';
import trineoTexture from './../assets/sleigh-obj/sleigh_body_basecolor.jpg';

// Functions and arrays for the communication with the API
import { agents, obstacles, initAgentsModel,
         update, getAgents, getObstacles } from '../libs/api_connection.js';

// Define the shader code, using GLSL 3.00
import vsColorGLSL from '../assets/shaders/vs_color.glsl?raw';
import fsColorGLSL from '../assets/shaders/fs_color.glsl?raw';

class APIConnectionScene extends Scene {

    // Variable for the scene settings
    settings = {
        // Speed in degrees
        rotationSpeed: {
            x: 10,
            y: 10,
            z: 10,
        },
        updateDelay: 1000,
    };

    // Duration of the animation in milliseconds
    camera: Camera3D;
    object: Object3DProgram;
    elapsed: number = 0;

    constructor(gl: WebGL2RenderingContext) {
        super(gl, {
            color: {vs: vsColorGLSL, fs: fsColorGLSL},
        });

        // Configure the camera for this scene
        this.camera = new Camera3D(
            0,              // ID
            10,             // Distance to target
            4,              // Azimut
            0.8,              // Elevation
            [0, 0, 10],
            [0, 0, 0]);
        // Place the camera in a different position, where it can view the scene
        this.camera.panOffset = [0, 0, 0];
        // Make the camera respond to keyboard events
        this.camera.setupControls();

        // Create a base cube object to be replicated in the scene
        const loader = new ObjLoader();

        // Primero cargamos los materiales
        loader.loadMtl(trineoMtl);

        // Después cargamos la geometría del modelo
        const objArrays: ObjArrays = loader.loadObj(trineo);

        // Creamos el objeto utilizando la geometría OBJ
        this.object = this.addObject('cube', 'color', objArrays, [1, 1, 1, 1]);

        // Cargamos la imagen como textura
        this.object.texture = twgl.createTexture(gl, {
            src: trineoTexture,
            flipY: true,
            min: gl.LINEAR,
            mag: gl.LINEAR,
        });
    }
    
    prepareObject(object: Object3DProgram, viewProjectionMatrix: Mat4): void {
        const v3_tra: Vec3 = object.posArray;
        const v3_sca: Vec3 = object.scaArray;

        // Define the scale according to the object type
        const objectType = (object as any).type;

        switch (objectType) {
            case "road":
                // Roads are flat surfaces
                v3_sca[0] = 1;
                v3_sca[1] = 0.05;
                v3_sca[2] = 1;
                break;

            case "building":
                // Buildings are taller
                v3_sca[0] = 0.9;
                v3_sca[1] = 1.5;
                v3_sca[2] = 0.9;
                break;

            case "traffic_light":
                // Traffic lights are small vertical objects
                v3_sca[0] = 0.15;
                v3_sca[1] = 0.8;
                v3_sca[2] = 0.15;
                break;

            case "destination":
                // Destinations are small markers
                v3_sca[0] = 0.4;
                v3_sca[1] = 0.15;
                v3_sca[2] = 0.4;
                break;
        }

        // Define the scale according to the object type
        const objectType = (object as any).type;

        switch (objectType) {
            case "road":
                // Roads are flat surfaces
                v3_sca[0] = 1;
                v3_sca[1] = 0.05;
                v3_sca[2] = 1;
                break;

            case "building":
                // Buildings are taller
                v3_sca[0] = 0.9;
                v3_sca[1] = 1.5;
                v3_sca[2] = 0.9;
                break;

            case "traffic_light":
                // Traffic lights are small vertical objects
                v3_sca[0] = 0.15;
                v3_sca[1] = 0.8;
                v3_sca[2] = 0.15;
                break;

            case "destination":
                // Destinations are small markers
                v3_sca[0] = 0.4;
                v3_sca[1] = 0.15;
                v3_sca[2] = 0.4;
                break;
        }

        const scaMat: Mat4 = M4.scale(v3_sca);
        const rotXMat: Mat4 = M4.rotationX(object.transforms.rr.x);
        const rotYMat: Mat4 = M4.rotationY(object.transforms.rr.y);
        const rotZMat: Mat4 = M4.rotationZ(object.transforms.rr.z);
        const traMat: Mat4 = M4.translation(v3_tra);

        let transforms: Mat4 = M4.identity();
        transforms = M4.multiply(scaMat, transforms);
        transforms = M4.multiply(rotXMat, transforms);
        transforms = M4.multiply(rotYMat, transforms);
        transforms = M4.multiply(rotZMat, transforms);
        transforms = M4.multiply(traMat, transforms);

        // Apply the projection to the final matrix
        const wvpMat: Mat4 = M4.multiply(viewProjectionMatrix, transforms);
        const normalMat = M4.transpose(M4.inverse(transforms));

        const uniforms = {
            u_world: transforms,
            u_worldViewProjection: wvpMat,
            u_worldInverseTransform: normalMat,
            u_ambientLight: [0.2, 0.2, 0.2, 1],
            u_diffuseLight: [0.7, 0.7, 0.7, 1],
            u_specularLight: [0.3, 0.3, 0.3, 1],
            u_shininess: object.shininess,
            u_lightWorldPosition: [10, 0, 10],
            u_viewWorldPosition: this.camera.posArray,
            u_texture: object.texture,
        };

        this.drawObject('cube', uniforms);
    }


    // Function to do the actual display of the scene
    async render(deltaTime: number): Promise<number> {
        const { gl } = this;

        // Clear the canvas
        gl.clearColor(0, 0, 0, 1);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

        // Tell webgl to cull faces
        gl.enable(gl.CULL_FACE);
        gl.enable(gl.DEPTH_TEST);

        // Scene uniforms
        const globalUniforms = {
            u_viewWorldPosition: this.camera.posArray,
        }
        // Set the global uniforms for all the programs used
        for (const [_name, program] of this.programs) {
            gl.useProgram(program.program);
            twgl.setUniforms(program, globalUniforms);
        }

        // Check for camera keys and update the camera position
        this.camera.checkKeys();
        const viewProjectionMatrix = this.camera.setupViewProjection(gl);

        this.renderObstacles(viewProjectionMatrix, deltaTime);
        this.renderAgents(viewProjectionMatrix, deltaTime);

        // Update the scene after the elapsed duration
        if (this.elapsed >= this.settings.updateDelay) {
            this.elapsed = 0;
            await update(this, 'cube');
        } else {
            this.elapsed += deltaTime;
        }

        return 0;
    }

    renderObstacles(
        viewProjectionMatrix: Mat4,
        deltaTime: number
    ): void {
        console.log("Obstacles to render:", obstacles.length);
        for (const object of obstacles) {
                this.prepareObject(object, viewProjectionMatrix);
        }
    }

    renderAgents(
        viewProjectionMatrix: Mat4,
        deltaTime: number
    ): void {
        console.log("Agentes a dibujar:", agents.length);
        for (const object of agents) {
                this.prepareObject(object, viewProjectionMatrix);
        }

    }

    // Setup UI controls to transform the object
    setupUI() {
        const gui = new GUI();

        const animFolder = gui.addFolder('Animation:')

        animFolder.add( this.settings, 'updateDelay', 0, 2000)
    }
}

/*
 * Main function to initialize the WebGL context, create the scene, and set up the UI.
 */
async function main(): Promise<number> {
    const canvas = document.querySelector('canvas');
    if (!canvas) {
        throw new Error('No canvas element found in the document');
    }

    const gl = canvas.getContext('webgl2');
    if (!gl) {
        throw new Error('WebGL2 is not supported by this browser');
    }

    const scene = new APIConnectionScene(gl);

    console.log("1. Initializing model...");
    await initAgentsModel();

    console.log("2. Getting agents...");
    await getAgents(scene, 'cube');

    console.log("3. Getting obstacles...");
    await getObstacles(scene, 'cube');

    console.log("4. Initializing scene...");
    scene.setupUI();
    scene.draw(0);

    return 0;
}

main()
