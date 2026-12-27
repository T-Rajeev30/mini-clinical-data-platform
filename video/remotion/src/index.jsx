import { registerRoot, Composition } from "remotion";
import { Crowd } from "./Crowd.jsx";

const shot = (id, seconds, props) => (
  <Composition key={id} id={id} component={Crowd} width={1920} height={1080} fps={30} durationInFrames={seconds * 30} defaultProps={props} />
);
registerRoot(() => [
  shot("hook", 8, { mode: "hook" }),
  shot("answer", 10, { mode: "answer" }),
  shot("blend", 9, { mode: "blend" }),
]);
