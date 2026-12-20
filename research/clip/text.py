from pathlib import Path
import numpy as np,onnxruntime as rt
from tokenizers import Tokenizer
from encoder import norm
root=Path(__file__).parent
encoder=rt.InferenceSession(str(root/'text_model_quantized.onnx'),providers=['CPUExecutionProvider'])
tokenizer=Tokenizer.from_file(str(root/'tokenizer.json'))
def vector(s):
 return norm(encoder.run(None,{'input_ids':np.array([tokenizer.encode(s).ids],np.int64)})[0][0])
parts=['side door of a car with its door handle','front bumper of a car below the headlight','back bumper of a car below the tail light','hood of a car above the grille','fender around the wheel arch of a car','trunk lid and tailgate of a car']
names=['car door','front bumper','rear bumper','hood of a car','car fender','car trunk lid']
types=[['a smooth dent in a metal car panel','a dented car body with a depression in the metal','a car with a dent but no scratches','a car panel bent inward'],['a car with scratches on the paint','surface scuff marks and white scratches on car paint','scratched paintwork on the side of a car','a close up of scrapes and paint transfer on a car'],['a car badly damaged in an accident','a car with both scratches and dents','a broken smashed car body with multiple kinds of damage','a crumpled car after a collision']]
a=[[f'a photo of a damaged {n}',f'a close up photo of a dented {n}',f'the damage is on the {s}',f'a photo of a damaged {s}'] for s,n in zip(parts,names)]
def matrix(sentences):return np.array([norm(np.mean([vector(s) for s in row],axis=0)) for row in sentences])
np.savez(root/'text.npz',part=matrix(a),kind=matrix(types))
