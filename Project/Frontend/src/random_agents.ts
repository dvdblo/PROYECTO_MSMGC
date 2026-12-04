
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
import { ObjLoader, type ObjArrays, type LightPoint } from '../libs/obj_loader.js';

import trineo from './../assets/models/sleigh-obj/sleigh-low.obj?raw';
import trineoMtl from './../assets/models/sleigh-obj/sleigh-low.mtl?raw';
import trineoTexture from './../assets/models/sleigh-obj/sleigh_body_basecolor.jpg';

import villa_navidena from './../assets/models/christmas-village-house-obj/christmas-village-house-low.obj?raw';
import villa_navidenaMtl from './../assets/models/christmas-village-house-obj/christmas-village-house-low.mtl?raw';
import villa_navidenaTexture from './../assets/models/christmas-village-house-obj/christmas-village-house_body_basecolor.jpg';

import casa_gengibre from './../assets/models/gingerbread-house-obj/gingerbread-house-low.obj?raw';
import casa_gengibreMtl from './../assets/models/gingerbread-house-obj/gingerbread-house-low.mtl?raw';
import casa_gengibreTexture from './../assets/models/gingerbread-house-obj/gingerbread-house_body_basecolor.jpg';

import cabaña_nevada from './../assets/models/snowy-cabin-obj/snowy-cabin-obj-low.obj?raw';
import cabaña_nevadaMtl from './../assets/models/snowy-cabin-obj/snowy-cabin-obj-low.mtl?raw';
import cabaña_nevadaTexture from './../assets/models/snowy-cabin-obj/snowy-cabin_body_basecolor.jpg';

import monstruo from './../assets/models/monstruo-obj/sombra_navidena_luces-low.obj?raw';
import monstruoMtl from './../assets/models/monstruo-obj/sombra_navidena_luces-low.mtl?raw';

import piso from './../assets/models/textura-piedra/Vol_23_1_Base_Color.png';

// Functions and arrays for the communication with the API
import {
    agents,
    obstacles,
    initAgentsModel,
    update,
    getAgents,
    getObstacles
} from '../libs/api_connection.js';

// Define the shader code, using GLSL 3.00
import vsColorGLSL from '../assets/shaders/vs_color.glsl?raw';
import fsColorGLSL from '../assets/shaders/fs_color.glsl?raw';

//Shaders and images for the ambient
import vsAmbientGLSL from '../assets/shaders/vs_ambient.glsl?raw';
import fsAmbientGLSL from '../assets/shaders/fs_ambient.glsl?raw';

import ambPx from './../assets/skybox/02_left.jpg';   // +X (right)
import ambNx from './../assets/skybox/04_right.jpg';   // -X (left)
import ambPy from './../assets/skybox/01_up.jpg';   // +Y (up)
import ambNy from './../assets/skybox/06_down.jpg';   // -Y (down)
import ambPz from './../assets/skybox/05_front.jpg';   // +Z (front)
import ambNz from './../assets/skybox/03_back.jpg';   // -Z (back)

//Shaders for falling snow
import vsSnowGLSL from '../assets/shaders/vs_snow.glsl?raw';
import fsSnowGLSL from '../assets/shaders/fs_snow.glsl?raw';

function loadImage(src: string): Promise<HTMLImageElement> {
    return new Promise((resolve, reject) => {
        const img = new Image();
        img.onload = () => resolve(img);
        img.onerror = () => reject(new Error(`Could not load ${src}`));
        img.src = src;
    });
}

function calculateModelFit(arrays: ObjArrays) {
    const positions = arrays.a_position.data;

    let minX = Infinity;
    let maxX = -Infinity;
    let minZ = Infinity;
    let maxZ = -Infinity;

    for (let i = 0; i < positions.length; i += 3) {
        minX = Math.min(minX, positions[i]);
        maxX = Math.max(maxX, positions[i]);

        minZ = Math.min(minZ, positions[i + 2]);
        maxZ = Math.max(maxZ, positions[i + 2]);
    }

    const width = maxX - minX;
    const depth = maxZ - minZ;

    const scaleX = 1 / width;
    const scaleZ = 1 / depth;

    return {
        scale: Math.min(scaleX, scaleZ),
        centerX: (minX + maxX) / 2,
        centerZ: (minZ + maxZ) / 2,
    };
}

type TrafficState = 'red' | 'green';

// Color of the light cast on the surroundings
const SIGNAL_LIGHT: Record<TrafficState, number[]> = {
    red:   [1.0, 0.1, 0.1],
    green: [0.1, 1.0, 0.2],
};

// Color of the eyes themselves (above 1 so they look very bright)
const SIGNAL_EMISSIVE: Record<TrafficState, number[]> = {
    red:   [1.0, 0.05, 0.05],
    green: [0.05, 1.0, 0.2],
};

// The server sends state = true for green and false for red
function signalState(object: Object3DProgram): TrafficState {
    return (object as any).state ? 'green' : 'red';
}

// How far (world units) the monster sinks under the floor when hidden
const SIGNAL_SINK = 0.5;

// Progress of the rise/sink animation: 0 = hidden, 1 = fully out
function signalProgress(object: Object3DProgram): number {
    return (object as any).signalAnim ?? 1;
}

// Smooth start and end
function easeInOut(t: number): number {
    return t * t * (3 - 2 * t);
}

// Yaw offset (radians) so each model's "front" points where we expect.
// Adjust after testing: Math.PI / 2, Math.PI, -Math.PI / 2
const MODEL_YAW_OFFSET: Record<string, number> = {
    gingerbread: 0,
    village: 0,
    cabin: 0,
    monster: 0,
    sleigh: 0,
};

// World units between cells (roads are 1x1)
const CELL = 1;

// Size of the snow volume (x, y, z) and number of flakes
const SNOW_BOX = [40, 15, 40];
const SNOW_COUNT = 4000;

// If the server's Y axis ends up mirrored in your world Z, change to -1
const Z_SIGN = 1;

// Direction of each road type, as sent by the server, in world (x, z)
const DIR_VECTORS: Record<string, [number, number]> = {
    Right: [1, 0],
    Left:  [-1, 0],
    Up:    [0, Z_SIGN],
    Down:  [0, -Z_SIGN],
};

class APIConnectionScene extends Scene {

    // Variable for the scene settings
    settings = {
        // Speed in degrees
        rotationSpeed: {
            x: 50,
            y: 50,
            z: 50,
        },
        updateDelay: 1000,
        lightRadius: 15.0,       // windows and other lights in the models
        lightIntensity: 0.15,     // windows and other lights in the models
        signalRadius: 3.0,      // traffic light eyes
        signalIntensity: 5.0,    // traffic light eyes
        signalAnimMs: 800,       // duration of the rise / sink animation
        //For snow
        snowSpeed: 1.0,
        snowSize: 0.04,
        snowWind: 0.2,
        snowOpacity: 0.9,
    };

    // Duration of the animation in milliseconds
    camera: Camera3D;
    object: Object3DProgram;
    elapsed: number = 0;

    modelFits: Record<string, {
        scale: number;
        centerX: number;
        centerZ: number;
    }> = {};

    modelLights: Record<string, LightPoint[]> = {};
    trafficFloors = new Map<Object3DProgram, Object3DProgram>();
    frameLightUniforms: Record<string, unknown> = {};

    snowTime = 0;

    constructor(gl: WebGL2RenderingContext) {
        super(gl, {
            color: {vs: vsColorGLSL, fs: fsColorGLSL},
            ambient: {vs: vsAmbientGLSL, fs: fsAmbientGLSL},
            snow: {vs: vsSnowGLSL, fs: fsSnowGLSL},
        });

        // Configure the camera
        this.camera = new Camera3D(
            0,
            10,
            3,
            1,
            [0, 0, 10],
            [0, 0, 0]
        );

        this.camera.panOffset = [10, 10, 0];
        this.camera.setupControls();

        // -----------------------------------
        // Sleigh
        // -----------------------------------

        const loader = new ObjLoader();
        loader.loadMtl(trineoMtl);

        const objArrays: ObjArrays = loader.loadObj(trineo);
        this.modelFits["sleigh"] = calculateModelFit(objArrays);
        this.modelLights["sleigh"] = loader.lightPoints;

        this.object = this.addObject(
            "sleigh",
            "color",
            objArrays,
            [1, 1, 1, 1]
        );

        this.object.texture = twgl.createTexture(gl, {
            src: trineoTexture,
            flipY: true,
            min: gl.LINEAR,
            mag: gl.LINEAR,
        });

        // -----------------------------------
        // Monster: traffic light
        // -----------------------------------

        const loaderMonstruo = new ObjLoader();
        loaderMonstruo.loadMtl(monstruoMtl);

        // Traffic light: only the eyes cast light
        loaderMonstruo.lightFilter = (_obj, matName) => /^Ojo/.test(matName);

        const monstruoArrays: ObjArrays =
            loaderMonstruo.loadObj(monstruo);

        this.modelFits["monster"] = calculateModelFit(monstruoArrays);
        this.modelLights["monster"] = loaderMonstruo.lightPoints; 

        const monsterObject = this.addObject(
            "monster",
            "color",
            monstruoArrays,
            [1, 1, 1, 1]
        );

        // -----------------------------------
        // Gingerbread house
        // -----------------------------------

        const loaderCasa = new ObjLoader();
        loaderCasa.loadMtl(casa_gengibreMtl);

        const casaArrays: ObjArrays =
            loaderCasa.loadObj(casa_gengibre);

        this.modelFits["gingerbread"] = calculateModelFit(casaArrays);
        this.modelLights["gingerbread"] = loaderCasa.lightPoints; 

        const gingerbreadObject = this.addObject(
            "gingerbread",
            "color",
            casaArrays,
            [1, 1, 1, 1]
        );

        // -----------------------------------
        // Christmas village house
        // -----------------------------------

        const loaderVilla = new ObjLoader();
        loaderVilla.loadMtl(villa_navidenaMtl);

        const villaArrays: ObjArrays =
            loaderVilla.loadObj(villa_navidena);

        this.modelFits["village"] = calculateModelFit(villaArrays);
        this.modelLights["village"] = loaderVilla.lightPoints;   

        const villageObject = this.addObject(
            "village",
            "color",
            villaArrays,
            [1, 1, 1, 1]
        );

        // -----------------------------------
        // Snowy cabin
        // -----------------------------------

        const loaderCabana = new ObjLoader();
        loaderCabana.loadMtl(cabaña_nevadaMtl);

        // Cabin: windows only, without the decorative bulbs
        loaderCabana.lightFilter = (_obj, matName) => /window_glow/.test(matName);

        const cabanaArrays: ObjArrays =
            loaderCabana.loadObj(cabaña_nevada);

        this.modelFits["cabin"] = calculateModelFit(cabanaArrays);
        this.modelLights["cabin"] = loaderCabana.lightPoints; 

        const cabinObject = this.addObject(
            "cabin",
            "color",
            cabanaArrays,
            [1, 1, 1, 1]
        );

        // -----------------------------------
        // Road
        // -----------------------------------
        // Custom geometry: no OBJ or MTL required.
        // The road occupies one complete cell on the XZ plane.

        const roadArrays: ObjArrays = {
            a_position: {
                numComponents: 3,
                data: [
                    -0.5, 0, -0.5,
                    -0.5, 0,  0.5,
                     0.5, 0, -0.5,

                     0.5, 0, -0.5,
                    -0.5, 0,  0.5,
                     0.5, 0,  0.5,
                ],
            },

            a_color: {
                numComponents: 4,
                data: [
                    1, 1, 1, 1,
                    1, 1, 1, 1,
                    1, 1, 1, 1,
                    1, 1, 1, 1,
                    1, 1, 1, 1,
                    1, 1, 1, 1,
                ],
            },

            a_normal: {
                numComponents: 3,
                data: [
                    0, 1, 0,
                    0, 1, 0,
                    0, 1, 0,
                    0, 1, 0,
                    0, 1, 0,
                    0, 1, 0,
                ],
            },

            a_texCoord: {
                numComponents: 2,
                data: [
                    0, 0,
                    0, 1,
                    1, 0,

                    1, 0,
                    0, 1,
                    1, 1,
                ],
            },
        };

        const roadObject = this.addObject(
            "road",
            "color",
            roadArrays,
            [1, 1, 1, 1]
        );

        // -----------------------------------
        // Cube: base cube / destination
        // -----------------------------------

        const cubeArrays = {
            a_position: {
                numComponents: 3,
                data: [
                    // Front
                    -0.5, -0.04,  0.5,
                    0.5, -0.04,  0.5,
                    -0.5,  0.04,  0.5,
                    -0.5,  0.04,  0.5,
                    0.5, -0.04,  0.5,
                    0.5,  0.04,  0.5,

                    // Back
                    -0.5, -0.04, -0.5,
                    -0.5,  0.04, -0.5,
                    0.5, -0.04, -0.5,
                    -0.5,  0.04, -0.5,
                    0.5,  0.04, -0.5,
                    0.5, -0.04, -0.5,

                    // Left
                    -0.5, -0.04, -0.5,
                    -0.5, -0.04,  0.5,
                    -0.5,  0.04, -0.5,
                    -0.5,  0.04, -0.5,
                    -0.5, -0.04,  0.5,
                    -0.5,  0.04,  0.5,

                    // Right
                    0.5, -0.04, -0.5,
                    0.5,  0.04, -0.5,
                    0.5, -0.04,  0.5,
                    0.5,  0.04, -0.5,
                    0.5,  0.04,  0.5,
                    0.5, -0.04,  0.5,

                    // Top
                    -0.5,  0.04, -0.5,
                    -0.5,  0.04,  0.5,
                    0.5,  0.04, -0.5,
                    -0.5,  0.04,  0.5,
                    0.5,  0.04,  0.5,
                    0.5,  0.04, -0.5,

                    // Bottom
                    -0.5, -0.04, -0.5,
                    0.5, -0.04, -0.5,
                    -0.5, -0.04,  0.5,
                    0.5, -0.04, -0.5,
                    0.5, -0.04,  0.5,
                    -0.5, -0.04,  0.5,
                ],
            },
            a_color: {
                numComponents: 4,
                data: Array(36).fill([1, 1, 1, 1]).flat(),
            },
            a_normal: {
                numComponents: 3,
                data: Array(36).fill([0, 1, 0]).flat(),
            },
            a_texCoord: {
                numComponents: 2,
                data: Array(36).fill([0, 0]).flat(),
            },
        };

        this.addObject("cube", "color", cubeArrays, [1, 1, 1, 1]);

        // -----------------------------------
        // Ambientbox
        // -----------------------------------
        const ambientArrays = {
            a_position: {
                numComponents: 3,
                data: [
                    -1, -1, -1,   1, -1, -1,   1,  1, -1,  -1,  1, -1,
                    -1, -1,  1,   1, -1,  1,   1,  1,  1,  -1,  1,  1,
                ],
            },
            indices: [
                0, 1, 2,  0, 2, 3,     // back
                4, 5, 6,  4, 6, 7,     // front
                0, 4, 7,  0, 7, 3,     // left
                1, 5, 6,  1, 6, 2,     // right
                3, 2, 6,  3, 6, 7,     // top
                0, 1, 5,  0, 5, 4,     // bottom
            ],
        };

        const ambientObject = this.addObject("ambientbox", "ambient", ambientArrays, [1, 1, 1, 1]);

        this.loadSkyboxTexture([ambPx, ambNx, ambPy, ambNy, ambPz, ambNz]);

        // -----------------------------------
        // Snow
        // -----------------------------------
        const snowPos: number[] = [];
        const snowSeed: number[] = [];
        for (let i = 0; i < SNOW_COUNT; i++) {
            snowPos.push(Math.random(), Math.random(), Math.random());
            snowSeed.push(Math.random());
        }

        this.addObject("snow", "snow", {
            a_position: { numComponents: 3, data: snowPos },
            a_seed:     { numComponents: 1, data: snowSeed },
        }, [1, 1, 1, 1]);

        // -----------------------------------
        // Load textures
        // -----------------------------------

        // Monster texture
        monsterObject.texture = twgl.createTexture(gl, {
            src: new Uint8Array([255, 255, 255, 255]),
            width: 1,
            height: 1,
            min: gl.LINEAR,
            mag: gl.LINEAR,
        });

        // Gingerbread texture
        gingerbreadObject.texture = twgl.createTexture(gl, {
            src: casa_gengibreTexture,
            flipY: true,
            min: gl.LINEAR,
            mag: gl.LINEAR,
        });

        // Village texture
        villageObject.texture = twgl.createTexture(gl, {
            src: villa_navidenaTexture,
            flipY: true,
            min: gl.LINEAR,
            mag: gl.LINEAR,
        });

        // Cabin texture
        cabinObject.texture = twgl.createTexture(gl, {
            src: cabaña_nevadaTexture,
            flipY: true,
            min: gl.LINEAR,
            mag: gl.LINEAR,
        });

        // Road texture
        roadObject.texture = twgl.createTexture(gl, {
            src: piso,
            flipY: true,
            min: gl.LINEAR,
            mag: gl.LINEAR,
        });
    }

    getModelMatrix(object: Object3DProgram, modelName: string): Mat4 {
        const v3_tra: Vec3 = object.posArray;
        const v3_sca: Vec3 = object.scaArray;

        const modelFit = this.modelFits[modelName];
        let scale = 1, centerX = 0, centerZ = 0;
        if (modelFit) {
            scale = modelFit.scale;
            centerX = modelFit.centerX;
            centerZ = modelFit.centerZ;
        }

        // Traffic light monsters sink and shrink when hidden
        let lift = 0;
        let grow = 1;
        if (modelName === 'monster') {
            const e = easeInOut(signalProgress(object));
            grow = e;
            lift = -SIGNAL_SINK * (1 - e);
        }

        const adjustedScale: Vec3 = V3.create(v3_sca[0] * scale * grow, v3_sca[1] * scale * grow, v3_sca[2] * scale * grow);
        const traMat: Mat4 = M4.translation(V3.create(v3_tra[0], v3_tra[1] + lift, v3_tra[2]));

        const scaMat: Mat4 = M4.scale(adjustedScale);
        const centerMat: Mat4 = M4.translation(V3.create(-centerX, 0, -centerZ));
        const rotXMat: Mat4 = M4.rotationX(object.transforms.rr.x);
        const rotYMat: Mat4 = M4.rotationY(object.transforms.rr.y);
        const rotZMat: Mat4 = M4.rotationZ(object.transforms.rr.z);

        let transforms: Mat4 = M4.multiply(scaMat, centerMat);
        transforms = M4.multiply(rotXMat, transforms);
        transforms = M4.multiply(rotYMat, transforms);
        transforms = M4.multiply(rotZMat, transforms);
        transforms = M4.multiply(traMat, transforms);
        return transforms;
    }

    prepareObject(
        object: Object3DProgram,
        viewProjectionMatrix: Mat4
    ): void {

        const modelName = (object as any).modelName || "cube";

        // Fully hidden monsters are not drawn
        if (modelName === 'monster' && signalProgress(object) < 0.02) return;

        //Código que antes estaba en este metodo
        const transforms: Mat4 = this.getModelMatrix(object, modelName); 

        // Apply the projection to the final matrix
        const wvpMat: Mat4 = M4.multiply(
            viewProjectionMatrix,
            transforms
        );

        const normalMat = M4.transpose(M4.inverse(transforms));

        const isSignal = modelName === 'monster';
        const state = signalState(object);

        const uniforms = {
            u_world: transforms,
            u_worldViewProjection: wvpMat,
            u_worldInverseTransform: normalMat,

            u_ambientLight: [0.2, 0.2, 0.2, 1],
            u_diffuseLight: [0.7, 0.7, 0.7, 1],
            u_specularLight: [0.3, 0.3, 0.3, 1],

            u_shininess: object.shininess,

            u_lightWorldPosition: [10, 20, 10],
            u_viewWorldPosition: this.camera.posArray,

            u_texture: object.texture,
            ...this.frameLightUniforms,
            u_useSignal: isSignal ? 1 : 0,
            u_signalColor: isSignal ? SIGNAL_EMISSIVE[state] : [0, 0, 0],
        };

        this.drawObject(modelName, uniforms);
    }

    async loadSkyboxTexture(urls: string[]): Promise<void> {
        const { gl } = this;

        // Wait until all six images are ready, keeping the order of the array
        const images = await Promise.all(urls.map(loadImage));

        const targets = [
            gl.TEXTURE_CUBE_MAP_POSITIVE_X,
            gl.TEXTURE_CUBE_MAP_NEGATIVE_X,
            gl.TEXTURE_CUBE_MAP_POSITIVE_Y,
            gl.TEXTURE_CUBE_MAP_NEGATIVE_Y,
            gl.TEXTURE_CUBE_MAP_POSITIVE_Z,
            gl.TEXTURE_CUBE_MAP_NEGATIVE_Z,
        ];

        const tex = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_CUBE_MAP, tex);
        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);

        images.forEach((img, i) => {
            gl.texImage2D(targets[i], 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
        });

        gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

        this.getObject('ambientbox').texture = tex;
    }

    drawSkybox(viewProjectionMatrix: Mat4): void {
        const { gl } = this;
        const amb = this.getObject('ambientbox');
        if (!amb.texture) return;
        const cam = this.camera.posArray;

        // The cube follows the camera, so the player can never reach it
        const model: Mat4 = M4.multiply(
            M4.translation(V3.create(cam[0], cam[1], cam[2])),
            M4.scale(V3.create(20, 20, 20))
        );
        const wvp: Mat4 = M4.multiply(viewProjectionMatrix, model);

        // The sky is a background: no depth, and we are looking at the inside faces
        gl.disable(gl.DEPTH_TEST);
        gl.disable(gl.CULL_FACE);
        gl.depthMask(false);

        this.drawObject('ambientbox', {
            u_worldViewProjection: wvp,
            u_skybox: amb.texture,
        });

        gl.depthMask(true);
        gl.enable(gl.DEPTH_TEST);
        gl.enable(gl.CULL_FACE);
    }

    drawSnow(viewProjectionMatrix: Mat4): void {
        const { gl } = this;
        const snow = this.getObject('snow');
        const cam = this.camera.posArray;

        // Transparent flakes: blend, but do not write depth
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        gl.depthMask(false);

        gl.useProgram(snow.programInfo.program);
        twgl.setUniforms(snow.programInfo, {
            u_viewProjection: viewProjectionMatrix,
            u_camPos: [cam[0], cam[1], cam[2]],
            u_box: SNOW_BOX,
            u_time: this.snowTime,
            u_speed: this.settings.snowSpeed,
            u_wind: this.settings.snowWind,
            u_size: this.settings.snowSize,
            u_opacity: this.settings.snowOpacity,
            u_viewportHeight: gl.drawingBufferHeight,
        });
        gl.bindVertexArray(snow.vao);
        twgl.drawBufferInfo(gl, snow.bufferInfo, gl.POINTS);

        gl.depthMask(true);
        gl.disable(gl.BLEND);
    }

    collectLights(max = 64): Record<string, unknown> {
        const cam = this.camera.posArray;
        const found: { pos: number[]; color: number[]; radius: number; d2: number }[] = [];

        for (const object of [...obstacles, ...agents]) {
            const modelName = (object as any).modelName;
            const points = this.modelLights[modelName];
            if (!points || points.length === 0) continue;

            const m = this.getModelMatrix(object, modelName);
            for (const p of points) {
                if (modelName === 'monster' && signalProgress(object) < 0.02) continue; //To ignore the traffic lights if monster is hidden

                // Transform the point by the matrix (column-major: translation in m[12..14])
                const [x, y, z] = p.position;
                const wx = m[0] * x + m[4] * y + m[8]  * z + m[12];
                const wy = m[1] * x + m[5] * y + m[9]  * z + m[13];
                const wz = m[2] * x + m[6] * y + m[10] * z + m[14];
                const d2 = (wx - cam[0]) ** 2 + (wy - cam[1]) ** 2 + (wz - cam[2]) ** 2;
                const isSignal = modelName === 'monster';
                const base = isSignal ? SIGNAL_LIGHT[signalState(object)] : p.color;
                const fade = isSignal ? easeInOut(signalProgress(object)) : 1;
                const k = (isSignal ? this.settings.signalIntensity : this.settings.lightIntensity) * fade;
                const color = base.map(c => c * k);
                const radius = isSignal ? this.settings.signalRadius : this.settings.lightRadius;
                found.push({ pos: [wx, wy, wz], color, radius, d2 });
                found.push({ pos: [wx, wy, wz], color, radius, d2 });
            }
        }

        found.sort((a, b) => a.d2 - b.d2);
        const sel = found.slice(0, max);

        const pos = new Float32Array(max * 3);
        const col = new Float32Array(max * 3);
        const rad = new Float32Array(max);
        sel.forEach((l, i) => {
            pos.set(l.pos, i * 3);
            col.set(l.color.slice(0, 3), i * 3);
            rad[i] = l.radius;
        });
        return {
            u_numLights: sel.length,
            u_lightPos: pos,
            u_lightColor: col,
            u_lightRadius: rad,
        };
    }

    private orientedCount = -1;

    // Closest road cell on the XZ plane
    nearestRoad(object: Object3DProgram): Object3DProgram | undefined {
        const px = object.transforms.t.x;
        const pz = object.transforms.t.z;
        let best: Object3DProgram | undefined = undefined;
        let bestD = Infinity;

        for (const o of obstacles) {
            if ((o as any).modelName !== 'road') continue;
            const d = (o.transforms.t.x - px) ** 2 + (o.transforms.t.z - pz) ** 2;
            if (d < bestD) {
                bestD = d;
                best = o;
            }
        }
        return best;
    }

    // Turn a static object to face the nearest road, snapped to 90 degrees
    faceNearestRoad(object: Object3DProgram, modelName: string): void {
        const road = this.nearestRoad(object);
        if (!road) return;

        const dx = road.transforms.t.x - object.transforms.t.x;
        const dz = road.transforms.t.z - object.transforms.t.z;
        if (dx === 0 && dz === 0) return;

        const step = Math.PI / 2;
        const yaw = Math.round(Math.atan2(dx, dz) / step) * step;
        object.transforms.rr.y = yaw + (MODEL_YAW_OFFSET[modelName] ?? 0);
    }

    // Direction (dx, dz) from a traffic light toward the street it controls
    controlledDirection(
        light: Object3DProgram,
        roadAt: Map<string, Object3DProgram>
    ): [number, number] | undefined {
        const lx = Math.round(light.transforms.t.x / CELL);
        const lz = Math.round(light.transforms.t.z / CELL);
        const sides: [number, number][] = [[1, 0], [-1, 0], [0, 1], [0, -1]];

        // 1) A neighboring road whose direction points into the light
        for (const [sx, sz] of sides) {
            const road = roadAt.get(`${lx + sx},${lz + sz}`);
            if (!road) continue;
            const d = DIR_VECTORS[(road as any).direction];
            if (d && d[0] === -sx && d[1] === -sz) return [sx, sz];
        }

        // 2) Fallback: a neighboring road that is not flowing away from the light
        let anyRoad: [number, number] | undefined = undefined;
        for (const [sx, sz] of sides) {
            const road = roadAt.get(`${lx + sx},${lz + sz}`);
            if (!road) continue;
            anyRoad = anyRoad ?? [sx, sz];
            const d = DIR_VECTORS[(road as any).direction];
            if (!d || d[0] * sx + d[1] * sz <= 0) return [sx, sz];
        }
        return anyRoad;
    }

    faceControlledStreet(
        light: Object3DProgram,
        roadAt: Map<string, Object3DProgram>
    ): void {
        const dir = this.controlledDirection(light, roadAt);
        if (!dir) {
            this.faceNearestRoad(light, 'monster');   // last resort
            return;
        }
        light.transforms.rr.y = Math.atan2(dir[0], dir[1]) + (MODEL_YAW_OFFSET['monster'] ?? 0);
    }

    // Create (once) and place a road tile under a traffic light,
    // pointing in the direction the traffic flows through it
    ensureTrafficFloor(
        light: Object3DProgram,
        roadAt: Map<string, Object3DProgram>
    ): void {
        let floor = this.trafficFloors.get(light);

        if (!floor) {
            floor = this.duplicateObject(
                `trafficFloor_${(light as any).serverId}`,
                'road'
            );
            (floor as any).modelName = 'road';
            (floor as any).type = 'road';
            this.trafficFloors.set(light, floor);
        }

        // Slightly below the light so its ground shadow does not flicker over it
        floor.setPosition(
            light.transforms.t.x,
            light.transforms.t.y - 0.01,
            light.transforms.t.z
        );

        // The light faces the incoming traffic, so the flow is the opposite way
        const dir = this.controlledDirection(light, roadAt);
        if (dir) {
            const fx = -dir[0];
            const fz = -dir[1];
            floor.transforms.rr.y = Math.atan2(fx, fz);
            (floor as any).direction = Object.keys(DIR_VECTORS).find(
                k => DIR_VECTORS[k][0] === fx && DIR_VECTORS[k][1] === fz
            );
        }
    }

    // Create (once) a road tile under a house, so it does not stand on the void
    ensureHouseFloor(house: Object3DProgram): void {
        let floor = this.trafficFloors.get(house);

        if (!floor) {
            floor = this.duplicateObject(
                `houseFloor_${(house as any).modelName}_${(house as any).serverId}`,
                'road'
            );
            (floor as any).modelName = 'road';
            (floor as any).type = 'road';
            this.trafficFloors.set(house, floor);
        }

        floor.setPosition(
            house.transforms.t.x,
            house.transforms.t.y - 0.01,
            house.transforms.t.z
        );
    }

    updateOrientations(deltaTime: number): void {

        // Houses and traffic lights: only recompute when the obstacles change
        if (this.orientedCount !== obstacles.length) {
            // Index the roads by cell, to look up neighbors quickly
            const roadAt = new Map<string, Object3DProgram>();
            for (const o of obstacles) {
                if ((o as any).modelName === 'road') {
                    roadAt.set(
                        `${Math.round(o.transforms.t.x / CELL)},${Math.round(o.transforms.t.z / CELL)}`,
                        o
                    );
                }
            }

            for (const o of obstacles) {
                const m = (o as any).modelName;
                if (m === 'monster') {
                    this.faceControlledStreet(o, roadAt);
                    this.ensureTrafficFloor(o, roadAt); 
                } else if (m === 'gingerbread' || m === 'village' || m === 'cabin') {
                    this.faceNearestRoad(o, m);
                    this.ensureHouseFloor(o);
                }
            }
            this.orientedCount = obstacles.length;
        }

        // Sleighs: face the direction of the current step (start -> target)
        for (const car of agents) {
            const a = car as any;
            if (!a.startPos || !a.targetPos) continue;   // not moving: keep the last heading

            let dx = a.targetPos[0] - a.startPos[0];
            let dz = a.targetPos[2] - a.startPos[2];
            if (dx * dx + dz * dz < 1e-6) continue;

            // Cars move on a grid: snap to the dominant axis so a step that starts
            // mid-animation does not produce a slightly tilted heading
            if (Math.abs(dx) > Math.abs(dz)) dz = 0; else dx = 0;

            const target = Math.atan2(dx, dz) + (MODEL_YAW_OFFSET['sleigh'] ?? 0);

            // Shortest turn, smoothed over ~150 ms
            let diff = target - car.transforms.rr.y;
            diff = Math.atan2(Math.sin(diff), Math.cos(diff));
            car.transforms.rr.y += diff * Math.min(1, deltaTime / 150);
        }
    }

    // Move each monster's animation progress toward its target:
    // green = out (1), red = hidden (0)
    updateSignalAnimations(deltaTime: number): void {
        const step = deltaTime / Math.max(1, this.settings.signalAnimMs);

        for (const o of obstacles) {
            if ((o as any).modelName !== 'monster') continue;

            const a = o as any;
            const target = a.state ? 0 : 1;

            // First time we see it: start directly in its current state
            if (a.signalAnim === undefined) {
                a.signalAnim = target;
                continue;
            }

            if (a.signalAnim < target) a.signalAnim = Math.min(target, a.signalAnim + step);
            else if (a.signalAnim > target) a.signalAnim = Math.max(target, a.signalAnim - step);
        }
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
        };

        // Set the global uniforms for all the programs used
        for (const [_name, program] of this.programs) {
            gl.useProgram(program.program);
            twgl.setUniforms(program, globalUniforms);
        }

        // Check for camera keys and update the camera position
        this.camera.checkKeys();

        const viewProjectionMatrix = this.camera.setupViewProjection(gl);

        this.drawSkybox(viewProjectionMatrix); 
        this.updateOrientations(deltaTime);  
        this.updateSignalAnimations(deltaTime); 
        this.frameLightUniforms = this.collectLights(64);

        this.renderObstacles(viewProjectionMatrix, deltaTime);
        this.renderAgents(viewProjectionMatrix, deltaTime);

        this.snowTime += deltaTime / 1000;
        this.drawSnow(viewProjectionMatrix);    

        // Update the scene after the elapsed duration
        if (this.elapsed >= this.settings.updateDelay) {
            this.elapsed = 0;
            await update(this);
        } else {
            this.elapsed += deltaTime;
        }

        return 0;
    }

    renderObstacles(
        viewProjectionMatrix: Mat4,
        deltaTime: number
    ): void {

        for (const object of obstacles) {
            this.prepareObject(object, viewProjectionMatrix);
        }
        for (const floor of this.trafficFloors.values()) {
            this.prepareObject(floor, viewProjectionMatrix);
        }
    }


    renderAgents(
        viewProjectionMatrix: Mat4,
        deltaTime: number
    ): void {

        for (const object of agents) {
            const agent = object as any;

            // Check whether the agent has a target position
            if (agent.targetPos && agent.startPos) {
                // Update animation time
                agent.animationElapsed += deltaTime;

                // Calculate animation progress (0 to 1)
                const duration = Math.max(1, this.settings.updateDelay);
                const progress = Math.min(agent.animationElapsed / duration, 1);

                // Calculate the interpolated position
                const x = agent.startPos[0] + (agent.targetPos[0] - agent.startPos[0]) * progress;
                const y = agent.startPos[1] + (agent.targetPos[1] - agent.startPos[1]) * progress;
                const z = agent.startPos[2] + (agent.targetPos[2] - agent.startPos[2]) * progress;

                // Update the visual position of the agent
                object.setPosition(x, y, z);

                // Finish the animation
                if (progress >= 1) {
                    object.setPosition(
                        agent.targetPos[0],
                        agent.targetPos[1],
                        agent.targetPos[2]
                    );

                    agent.startPos = null;
                    agent.targetPos = null;
                    agent.animationElapsed = 0;
                }
            }
            // Draw the agent in its current position
            this.prepareObject(object, viewProjectionMatrix);
        }
    }


    // Setup UI controls to transform the object
    setupUI() {

        const gui = new GUI();
        gui.add(this.settings, 'lightRadius', 0.5, 15).name('Light radius');
        gui.add(this.settings, 'lightIntensity', 0, 3).name('Light intensity');
        
        gui.add(this.settings, 'signalRadius', 0.5, 15).name('Traffic light radius');
        gui.add(this.settings, 'signalIntensity', 0, 5).name('Traffic light intensity');

        const animFolder = gui.addFolder('Animation:');
        animFolder.add(this.settings, 'signalAnimMs', 100, 2000).name('Traffic light anim (ms)');
        animFolder.add(this.settings, 'updateDelay', 0, 2000);

        const snowFolder = gui.addFolder('Snow:');
        snowFolder.add(this.settings, 'snowSpeed', 0, 5).name('Fall speed');
        snowFolder.add(this.settings, 'snowSize', 0.01, 0.15).name('Flake size');
        snowFolder.add(this.settings, 'snowWind', -2, 2).name('Wind');
        snowFolder.add(this.settings, 'snowOpacity', 0, 1).name('Opacity');
    }
}


/*
 * Main function to initialize the WebGL context,
 * create the scene, and set up the UI.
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

    await getAgents(scene, 'sleigh');

    console.log("3. Getting obstacles...");

    await getObstacles(scene, 'cube');

    console.log("4. Initializing scene...");

    scene.setupUI();

    scene.draw(0);

    return 0;
}

main();
