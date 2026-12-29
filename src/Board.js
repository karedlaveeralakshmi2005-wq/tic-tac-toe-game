// import React, {Component} from "react";
// import Square from "./Square";

// function Board({ board, onSquareClick, gameActive }) {
//     return (
//         <div className="board">
//             {board.map((value, index) => (
//                 <Square
//                     key={index}
//                     value={value}
//                     onClick={() => onSquareClick(index)}
//                     disabled={!gameActive || value !== null}
//                 />
//             ))}
//         </div>
//     );
// }

// export default Board;

// function Square({ value }) {
//   return <button className="square">{value}</button>;
// }

// export default function Board() {
//   return (
//     <>
//       <div className="board-row">
//         <Square value="1" />
//         <Square value="2" />
//         <Square value="3" />
//       </div>
//       <div className="board-row">
//         <Square value="4" />
//         <Square value="5" />
//         <Square value="6" />
//       </div>
//       <div className="board-row">
//         <Square value="7" />
//         <Square value="8" />
//         <Square value="9" />
//       </div>
//     </>
//   );
// }