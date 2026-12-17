import * as THREE from 'three';

// A graphic score driven by the four horn feeds, not an acoustic measurement.
export function lightField(scene, W, L) {
  const vertices = [];
  for (let j = 0; j < 225; j++)
    for (let i = 0; i < 161; i++) vertices.push(W * (i / 160 - 0.5), 0.02, L * (j / 224 - 0.5));
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  const uniforms = {
    clock: { value: 0 },
    horns: { value: Array.from({ length: 4 }, () => new THREE.Vector3()) },
  };
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms,
    vertexShader: `
      uniform float clock;
      uniform vec3 horns[4];
      varying float glow;
      void main(){
        float field=0.;
        for(int j=0;j<4;j++){
          float r=distance(position.xz,horns[j].xy);
          field+=horns[j].z*sin(1.7*r-clock*4.)*exp(-.095*r);
        }
        glow=.16+pow(abs(field),1.4)*1.8;
        vec3 p=position;
        p.y+=abs(field)*1.25;
        vec4 eye=modelViewMatrix*vec4(p,1.);
        gl_Position=projectionMatrix*eye;
        gl_PointSize=clamp((38.+glow*24.)/-eye.z,1.,5.);
      }`,
    fragmentShader: `
      varying float glow;
      void main(){
        float a=1.-smoothstep(.15,.5,length(gl_PointCoord-.5));
        gl_FragColor=vec4(.26,.72,1.,glow*a);
      }`,
  });
  const field = new THREE.Points(geo, material);
  scene.add(field);
  const ids = ['nw-L', 'ne-L', 'sw-L', 'se-L'];
  return (enabled, t, player) => {
    field.visible = enabled;
    if (!enabled) return;
    uniforms.clock.value = t;
    ids.forEach((id, j) => {
      const [x, z] = player.feeds(id)[0].p;
      uniforms.horns.value[j].set(x - W / 2, z - L / 2, Math.sqrt(player.intensity(id)));
    });
  };
}

export function instruments(audio, output) {
  const split = audio.createChannelSplitter(2);
  output.connect(split);
  const meters = [...document.querySelectorAll('.vu')].map((canvas, i) => {
    const analyser = audio.createAnalyser();
    analyser.fftSize = 2048;
    split.connect(analyser, i);
    const data = new Float32Array(analyser.fftSize);
    const c = canvas.getContext('2d');
    const polar = (u, r) => [200 + Math.sin(u * 1.36 - 0.68) * r, 291 - Math.cos(u * 1.36 - 0.68) * r];
    const face = document.createElement('canvas');
    face.width = 400;
    face.height = 152;
    const ink = face.getContext('2d'),
      gradient = ink.createRadialGradient(200, 86, 8, 200, 86, 240);
    gradient.addColorStop(0, '#9feaff');
    gradient.addColorStop(0.64, '#51bfee');
    gradient.addColorStop(1, '#0b598e');
    ink.fillStyle = gradient;
    ink.fillRect(0, 0, 400, 152);
    ink.textAlign = 'center';
    ink.font = 'bold 15px monospace';
    for (let j = 0; j <= 50; j++) {
      const u = j / 50;
      ink.strokeStyle = ink.fillStyle = u > 0.8 ? '#9a2e19' : '#072c44';
      ink.lineWidth = j % 5 ? 1.4 : 3;
      ink.beginPath();
      ink.moveTo(...polar(u, 246));
      ink.lineTo(...polar(u, j % 5 ? 238 : 229));
      ink.stroke();
      if (j % 10 === 0) ink.fillText(['−50', '−40', '−30', '−20', '−10', '0'][j / 10], ...polar(u, 261));
    }
    ink.fillStyle = '#144966';
    ink.fillText((i ? 'R' : 'L') + '   /   dBFS', 200, 122);
    let needle = 0;
    return () => {
      analyser.getFloatTimeDomainData(data);
      let sum = 0;
      for (const v of data) sum += v * v;
      const level = Math.max(0, Math.min(1, 1 + Math.log10(sum / data.length + 1e-12) / 5));
      needle += (level - needle) * (level > needle ? 0.33 : 0.11);
      c.drawImage(face, 0, 0);
      c.strokeStyle = '#02161d';
      c.lineWidth = 3;
      c.beginPath();
      c.moveTo(200, 291);
      c.lineTo(...polar(needle, 240));
      c.stroke();
    };
  });
  const title = document.querySelector('#nowPlaying');
  return () => {
    if (!document.body.classList.contains('listening')) return;
    const track = document.querySelector('#track').selectedOptions[0].textContent;
    if (title.textContent !== track) title.textContent = track;
    for (const draw of meters) draw();
  };
}
