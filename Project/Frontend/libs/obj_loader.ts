/*
 * Class to read a model stored in Wavefront OBJ format, and its associated MTL file for materials.
 * For every model, there should be an instance of this class.
 *
 * Also detects the faces that belong to light sources (windows, street lamps,
 * traffic lights) and returns one point per connected piece.
 *
 * Gilberto Echeverria
 * 2025-07-29
 */


'use strict';

// Description of the material properties that can be read from an MTL file
export interface Material {
    Ns?: number;  // Specular coefficient ("Shininess")
    Ka?: number[];  // The ambient a_color
    Ks?: number[];  // The specular a_color
    Kd?: number[];  // The diffuse color
    Ke?: number[];   // Emissive color (can be > 1)
}

interface FaceRecord {
    v: string;  // Vertex index
    t?: string;  // Texture index (optional)
    n?: string;  // Normal index (optional)
}

// Temporary arrays to store the values in the OBJ file
interface ObjData {
    vertices: number[][];
    normals: number[][];
    textures: number[][];
    faces: FaceRecord[];
}

interface AtrributeArray {
    numComponents: number;
    data: number[];
}

// Final structure to be extported, in the format expected by WebGL
export interface ObjArrays {
    a_position: AtrributeArray;
    a_color: AtrributeArray;
    a_normal: AtrributeArray;
    a_texCoord: AtrributeArray;
    a_emissive?: AtrributeArray;
    a_lightMask?: AtrributeArray;
}

// A light source found inside the model (in the model's own coordinates)
export interface LightPoint {
    position: number[];   // centroid of the piece
    color: number[];      // Kd of the material (RGB)
    name: string;
}

// Decides whether a face belongs to a light source
export type LightFilter = (objName: string, matName: string, mat?: Material) => boolean;

// Default: yellow material. Check the real Kd values in your .mtl and adjust.
const defaultLightFilter: LightFilter = (_obj, _matName, mat) => {
    const ke = mat?.Ke;
    return !!ke && Math.max(ke[0], ke[1], ke[2]) > 0;
};

// A face that was identified as a light, before grouping into pieces
interface LightFace {
    verts: number[];   // vertex indices (already resolved, 1-based like objData)
    color: number[];
}

export class ObjLoader {
    private materials: Record<string, Material> = {};
    private materialInUse: Material | undefined = undefined;

    // Light detection
    public lightFilter: LightFilter = defaultLightFilter;
    public lightPoints: LightPoint[] = [];
    private currentObjName = '';
    private currentMatName = '';
    private currentFaceIsLight = false;

    /*
     * Convert an index from the OBJ file into an index into our arrays.
     * Positive indices start at 1 (we have a dummy item at 0).
     * Negative indices are relative to the end of the list.
     */
    private resolveIndex(str: string, listLength: number): number {
        const n = Number(str);
        return n < 0 ? listLength + n : n;
    }

    /*
     * Extract the elements in a face as encoded in an OBJ file.
     * As faces are read, pass the information into the array that will be used
     * to draw the object in WebGL.
     * Faces with more than 3 vertices are split into triangles.
     *
     * Receives:
     *  - parts: an array of strings found after the 'f' in the OBJ file.
     *  - objData: arrays with the values for vertex positions, vertex normals
     *       and texture coordinates. All previously read from the file.
     *  - arrays: structure that will be filled with the correspoinding data
     *       in the order required.
     *
     * Returns the vertex indices of the face (used to detect light sources).
     */
    parseFace(parts: string[], objData: ObjData, arrays: ObjArrays): number[] {
        // A face in OBJ looks like:  f 2164/65/2164 2172/76/2172 1725/77/1725
        // This represents a triangle, delimited by vertices 2164, 2172 and 1725.
        // The texture coordinates are 65, 76 and 77.
        // The normals corresponding to the vertices are: 2164, 2172 and 1725.

        // Split each element into [vertex, texture, normal]
        const faceVerts: string[][] = parts
            .slice(1)
            .filter(p => p !== '')
            .map(face => face.split('/'));

        // Triangulate (fan): a triangle stays the same, a quad becomes 2 triangles
        const ordered: string[][] = [];
        for (let i = 1; i < faceVerts.length - 1; i++) {
            ordered.push(faceVerts[0], faceVerts[i], faceVerts[i + 1]);
        }

        ordered.forEach(vert => {
            if (vert[0] === '') return;

            // First element is the vertex index
            const vIndex = this.resolveIndex(vert[0], objData.vertices.length);
            arrays.a_position.data.push(...objData.vertices[vIndex]);

            // Second element is the texture index
            if (vert.length > 1 && vert[1] != "") {
                const tIndex = this.resolveIndex(vert[1], objData.textures.length);
                arrays.a_texCoord.data.push(...objData.textures[tIndex]);
            }
            // Third element is the normal index
            if (vert.length > 2 && vert[2] != "") {
                const nIndex = this.resolveIndex(vert[2], objData.normals.length);
                arrays.a_normal.data.push(...objData.normals[nIndex]);
            }

            // Assign the color for the vertex
            if (this.materialInUse?.Kd) {
                arrays.a_color.data.push(...this.materialInUse.Kd, 1);
            } else {
                // Force a color for each vertex
                arrays.a_color.data.push(0.4, 0.4, 0.4, 1);
            }
            // Emissive color of the vertex (0 if the material does not glow)
            arrays.a_emissive!.data.push(...(this.materialInUse?.Ke ?? [0, 0, 0]));
            arrays.a_lightMask!.data.push(this.currentFaceIsLight ? 1 : 0);
            // This is not really necessary, but just in case
            objData.faces.push({v: vert[0], t: vert[1], n: vert[2]});
        });

        // Original vertices of the face, for light detection
        return faceVerts
            .filter(v => v[0] !== '')
            .map(v => this.resolveIndex(v[0], objData.vertices.length));
    }

    /*
     * Group the faces that are light sources into connected pieces
     * (faces that share vertices) and compute the centroid of each piece.
     * Uses union-find over the vertex indices.
     */
    private buildLightPoints(lightFaces: LightFace[], vertices: number[][]): LightPoint[] {
        const parent = new Map<number, number>();

        const find = (a: number): number => {
            let root = a;
            while (parent.get(root) !== root) root = parent.get(root)!;
            // Path compression
            while (parent.get(a) !== root) {
                const next = parent.get(a)!;
                parent.set(a, root);
                a = next;
            }
            return root;
        };

        // Color of each vertex (taken from the face that uses it)
        const vertexColor = new Map<number, number[]>();

        // Join all the vertices of each face into the same set
        for (const face of lightFaces) {
            for (const v of face.verts) {
                if (!parent.has(v)) parent.set(v, v);
                if (!vertexColor.has(v)) vertexColor.set(v, face.color);
            }
            const root = find(face.verts[0]);
            for (const v of face.verts) {
                parent.set(find(v), root);
            }
        }

        // Collect the vertices of each connected piece
        const groups = new Map<number, number[]>();
        for (const v of parent.keys()) {
            const r = find(v);
            if (!groups.has(r)) groups.set(r, []);
            groups.get(r)!.push(v);
        }

        // One light per piece, located at the centroid
        const points: LightPoint[] = [];
        let n = 0;
        for (const verts of groups.values()) {
            const c = [0, 0, 0];
            for (const v of verts) {
                c[0] += vertices[v][0];
                c[1] += vertices[v][1];
                c[2] += vertices[v][2];
            }
            points.push({
                position: c.map(x => x / verts.length),
                color: [...(vertexColor.get(verts[0]) ?? [1, 0.9, 0.6])],
                name: `light_${n++}`,
            });
        }
        return points;
    }

    private lightColorOf(mat?: Material): number[] {
        const ke = mat?.Ke;
        if (ke && Math.max(ke[0], ke[1], ke[2]) > 0) {
            const m = Math.max(ke[0], ke[1], ke[2]);
            return [ke[0] / m, ke[1] / m, ke[2] / m];   // normalized, keeps the hue
        }
        return mat?.Kd ?? [1, 0.9, 0.6];
    }

    /*
     * Read the contents of an OBJ file received as a string.
     * Return an object called arrays, with the arrays necessary to build a
     * Vertex Array Object (VAO) for WebGL.
     * The light sources found are stored in this.lightPoints.
     */
    loadObj(objString: string): ObjArrays {

        // Initialize a dummy item in the lists as index 0
        // This will make it easier to handle indices starting at 1 as used by OBJ
        const objData: ObjData = {
            vertices: [ [0, 0, 0] ],
            normals: [ [0, 0, 0] ],
            textures: [ [0, 0, 0] ],
            faces: [ ],
        };

        // The array with the attributes that will be passed to WebGL
        const arrays: ObjArrays = {
            a_position: { numComponents: 3, data: [ ] },
            a_color:    { numComponents: 4, data: [ ] },
            a_normal:   { numComponents: 3, data: [ ] },
            a_texCoord: { numComponents: 2, data: [ ] },
            a_emissive: { numComponents: 3, data: [ ] },
            a_lightMask: { numComponents: 1, data: [ ] }
        };

        // Faces that were identified as light sources
        const lightFaces: LightFace[] = [];
        this.currentObjName = '';
        this.currentMatName = '';

        let partInfo: number[];
        const lines = objString.split('\n');
        lines.forEach(line => {
            const parts = line.trim().split(/\s+/);
            switch (parts[0]) {
                case 'v':
                    // Ignore the first part (the keyword),
                    // remove any empty elements and convert them into a number
                    partInfo = parts.slice(1).filter(v => v != '').map(Number);
                    objData.vertices.push(partInfo);
                    break;
                case 'vn':
                    partInfo = parts.slice(1).filter(vn => vn != '').map(Number);
                    objData.normals.push(partInfo);
                    break;
                case 'vt':
                    partInfo = parts.slice(1).filter(vt => vt != '').map(Number);
                    objData.textures.push(partInfo);
                    break;
                case 'o':
                case 'g':
                    // Name of the object / group (useful to filter lights by name)
                    this.currentObjName = parts[1] ?? '';
                    break;
                case 'f': {
                    const isLight = this.lightFilter(this.currentObjName, this.currentMatName, this.materialInUse);
                    this.currentFaceIsLight = isLight;
                    const faceIndices = this.parseFace(parts, objData, arrays);
                    if (isLight) {
                        lightFaces.push({
                            verts: faceIndices,
                            color: this.lightColorOf(this.materialInUse),
                        });
                    }
                    break;
                }
                case 'usemtl':
                    this.currentMatName = parts[1];
                    // Check that the material is defined in the MTL file
                    if (Object.prototype.hasOwnProperty.call(this.materials, parts[1])) {
                        // Set the active material to asign it to any face read afterwards
                        this.materialInUse = this.materials[parts[1]];
                    }
                    break;
            }
        });

        this.lightPoints = this.buildLightPoints(lightFaces, objData.vertices);

        //console.log("ATTRIBUTES:")
        //console.log(arrays);

        //console.log("OBJ DATA:")
        //console.log(objData);

        return arrays;
    }

    /*
     * Read the contents of an MTL file received as a string
     * Return an object containing all the materials described inside,
     * with their illumination attributes.
     */
    loadMtl(mtlString: string): void {
        let currentMtl: Material = {};

        let lines = mtlString.split('\n');
        lines.forEach(line => {
            const parts = line.trim().split(/\s+/);
            switch (parts[0]) {
                case 'newmtl':
                    // Add a new entry into the object
                    this.materials[parts[1]] = {};
                    currentMtl = this.materials[parts[1]];
                    break;
                case 'Ns':  // Specular coefficient ("Shininess")
                    currentMtl.Ns = Number(parts[1]);
                    break;
                case 'Kd':  // The diffuse color
                    currentMtl.Kd = parts.slice(1).filter(v => v != '').map(Number);
                    break;
                case 'Ka':  // The ambient color
                    currentMtl.Ka = parts.slice(1).filter(v => v != '').map(Number);
                    break;
                case 'Ks':  // The specular color
                    currentMtl.Ks = parts.slice(1).filter(v => v != '').map(Number);
                    break;
                case 'Ke':  // The emissive color
                    currentMtl.Ke = parts.slice(1).filter(v => v != '').map(Number);
                    break;
            }
        });
    }
}