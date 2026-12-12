export const groups = {
  top: 'Tops', bottom: 'Bottoms', onesie: 'Onesies', shoes: 'Shoes', extras: 'Hats / Extras',
};

const styles = [
  ['tee','top','T-shirt','Petal:#e8a2a6,Lilac:#aea4dc,Ink:#39435e'],
  ['sleeve','top','Long sleeve','Cloud:#efe9df,Plum:#85618b'],
  ['hoodie','top','Hoodie','Sage:#96ab9b,Lavender:#aca2dc'],
  ['jacket','top','Jacket','Cocoa:#a77260,Onyx:#353854'],
  ['tank','top','Tank','Peach:#eaa68e,Slate:#718ba9'],
  ['sweater','top','Sweater','Cream:#e8d1ac,Berry:#a85879'],
  ['jeans','bottom','Jeans','Indigo:#526687,Washed:#829db8'],
  ['shorts','bottom','Shorts','Sand:#d0aa80,Plum:#81658c'],
  ['joggers','bottom','Joggers','Charcoal:#4a4758,Moss:#778f78'],
  ['skirt','bottom','Skirt','Rose:#cc879b,Lilac:#aa9ad4'],
  ['chinos','bottom','Chinos','Toffee:#ae8664,Sage:#9ca285'],
  ['sneakers','shoes','Sneakers','Cream:#e9dfc5,Lilac:#a999d5'],
  ['boots','shoes','Boots','Cocoa:#775548,Ink:#393747'],
  ['sandals','shoes','Sandals','Caramel:#ba8e60'],
  ['hightops','shoes','High-tops','Rose:#c789a2'],
  ['cap','hat','Cap','Indigo:#63678e'],
  ['beanie','hat','Beanie','Lilac:#ac92cf'],
  ['glasses','eyewear','Sunglasses','Onyx:#332e49'],
  ['backpack','bag','Backpack','Clay:#b8786e'],
  ['bear','onesie','Bear onesie','Honey:#cb905f,Cocoa:#875c50'],
  ['bunny','onesie','Bunny onesie','Blush:#e79eb6,Lilac:#ac94dc'],
  ['dino','onesie','Dino onesie','Mint:#60bba5,Ocean:#588cbe'],
  ['dress','top','Dress','Lilac:#a68ac4'],
];

export const catalog = styles.flatMap(([shape, slot, name, colors]) => colors.split(',').map(swatch => {
  const [colorName, color] = swatch.split(':');
  return {
    id: shape + '-' + colorName.toLowerCase(), name, colorName, color, shape,
    group: ['hat','eyewear','bag'].includes(slot) ? 'extras' : slot,
    slots: slot === 'onesie' || shape === 'dress' ? ['top', 'bottom'] : [slot],
    model: null, // Optional GLB URL. Models share the procedural rig's scale and origin.
  };
}));
