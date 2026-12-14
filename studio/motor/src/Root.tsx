import React from 'react';
import {Composition} from 'remotion';
import {Estudio, Props} from './Estudio';
import {Diretor, PropsDiretor} from './Diretor';

export const Root: React.FC = () => (<>
  <Composition id="Estudio" component={Estudio as React.FC<any>} fps={30} width={1080} height={1920} durationInFrames={300}
    defaultProps={{} as Props}
    calculateMetadata={({props}) => ({durationInFrames: Math.round(((props as Props).total || 10) * 30)})} />
  <Composition id="Diretor" component={Diretor as React.FC<any>} fps={30} width={1080} height={1920} durationInFrames={300} defaultProps={{} as PropsDiretor}
    calculateMetadata={({props}) => ({durationInFrames: Math.round(((props as PropsDiretor).total || 10) * 30)})} />
</>);
