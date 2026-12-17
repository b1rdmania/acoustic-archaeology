import { render } from './render.js';
onmessage = ({ data }) => {
  const result = render(data);
  postMessage(
    result,
    result.flatMap((c) => c.ir.map((a) => a.buffer)),
  );
};
