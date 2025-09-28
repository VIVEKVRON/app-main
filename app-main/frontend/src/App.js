import React, { useState, useRef, useCallback } from 'react';
import './App.css';
import { Button } from './components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Separator } from './components/ui/separator';
import { Progress } from './components/ui/progress';
import { Upload, Camera, Recycle, Trash2, DollarSign, Info, Sparkles } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [selectedImage, setSelectedImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [classification, setClassification] = useState(null);
  const [isClassifying, setIsClassifying] = useState(false);
  const [classificationHistory, setClassificationHistory] = useState([]);
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);

  const handleImageSelect = useCallback((file) => {
    if (file && file.type.startsWith('image/')) {
      setSelectedImage(file);
      const reader = new FileReader();
      reader.onload = (e) => setImagePreview(e.target.result);
      reader.readAsDataURL(file);
      setClassification(null);
    } else {
      toast.error('Please select a valid image file');
    }
  }, []);

  const handleFileUpload = (event) => {
    const file = event.target.files[0];
    if (file) handleImageSelect(file);
  };

  const handleCameraCapture = (event) => {
    const file = event.target.files[0];
    if (file) handleImageSelect(file);
  };

  const classifyWaste = async () => {
    if (!selectedImage) {
      toast.error('Please select an image first');
      return;
    }

    setIsClassifying(true);
    const formData = new FormData();
    formData.append('file', selectedImage);

    try {
      const response = await fetch(`${API}/classify`, {
        method: 'POST',
        body: formData,
      });

      const result = await response.json();

      if (result.success && result.classification) {
        setClassification(result.classification);
        toast.success('Waste classified successfully!');
      } else {
        toast.error(result.error || 'Classification failed');
      }
    } catch (error) {
      console.error('Classification error:', error);
      toast.error('Failed to classify waste. Please try again.');
    } finally {
      setIsClassifying(false);
    }
  };

  const resetClassification = () => {
    setSelectedImage(null);
    setImagePreview(null);
    setClassification(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
    if (cameraInputRef.current) cameraInputRef.current.value = '';
  };

  const getMaterialColor = (materialType) => {
    const colorMap = {
      'iron': 'bg-gray-600',
      'steel': 'bg-slate-700',
      'aluminum': 'bg-blue-500',
      'copper': 'bg-orange-600',
      'brass': 'bg-yellow-600',
      'nickel': 'bg-green-600',
      'pvc': 'bg-purple-500',
      'pet': 'bg-blue-400',
      'hdpe': 'bg-green-500',
      'ldpe': 'bg-green-400',
      'pp': 'bg-indigo-500',
      'ps': 'bg-red-400',
      'paper': 'bg-amber-500',
      'cardboard': 'bg-orange-500',
      'glass': 'bg-teal-500',
      'electronics': 'bg-violet-600',
      'lead': 'bg-gray-800',
      'zinc': 'bg-blue-600',
      'tin': 'bg-gray-500',
      'stainless_steel': 'bg-slate-600'
    };
    return colorMap[materialType] || 'bg-gray-500';
  };

  const formatMaterialName = (materialType) => {
    return materialType.split('_').map(word => 
      word.charAt(0).toUpperCase() + word.slice(1)
    ).join(' ');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-emerald-50 via-teal-50 to-cyan-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-md border-b border-emerald-200/50 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="bg-gradient-to-br from-emerald-500 to-teal-600 p-2 rounded-xl">
                <Recycle className="h-8 w-8 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold bg-gradient-to-r from-emerald-600 to-teal-600 bg-clip-text text-transparent">
                  EcoSort
                </h1>
                <p className="text-sm text-gray-600">AI-Powered Waste Classification</p>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          
          {/* Left Column - Image Upload & Controls */}
          <div className="space-y-6">
            <Card className="bg-white/80 backdrop-blur-sm border-emerald-200/50 shadow-lg">
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <Sparkles className="h-5 w-5 text-emerald-600" />
                  <span>Upload Waste Image</span>
                </CardTitle>
                <CardDescription>
                  Take a photo or upload an image of waste material for AI classification
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                
                {/* Image Preview */}
                {imagePreview ? (
                  <div className="relative">
                    <img
                      src={imagePreview}
                      alt="Selected waste"
                      className="w-full h-64 object-cover rounded-lg border-2 border-emerald-200"
                    />
                    <Button
                      onClick={resetClassification}
                      variant="destructive"
                      size="sm"
                      className="absolute top-2 right-2"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                ) : (
                  <div className="border-2 border-dashed border-emerald-300 rounded-lg p-8 text-center bg-emerald-50/50">
                    <div className="space-y-4">
                      <div className="bg-emerald-100 p-4 rounded-full w-16 h-16 mx-auto flex items-center justify-center">
                        <Upload className="h-8 w-8 text-emerald-600" />
                      </div>
                      <div>
                        <p className="text-gray-600">No image selected</p>
                        <p className="text-sm text-gray-500">Upload or capture an image to begin</p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Upload Buttons */}
                <div className="grid grid-cols-2 gap-4">
                  <Button
                    onClick={() => fileInputRef.current?.click()}
                    variant="outline"
                    className="border-emerald-300 hover:bg-emerald-50 text-emerald-700"
                  >
                    <Upload className="h-4 w-4 mr-2" />
                    Upload Photo
                  </Button>
                  <Button
                    onClick={() => cameraInputRef.current?.click()}
                    variant="outline"
                    className="border-emerald-300 hover:bg-emerald-50 text-emerald-700"
                  >
                    <Camera className="h-4 w-4 mr-2" />
                    Take Photo
                  </Button>
                </div>

                {/* Hidden Inputs */}
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  onChange={handleFileUpload}
                  className="hidden"
                />
                <input
                  ref={cameraInputRef}
                  type="file"
                  accept="image/*"
                  capture="environment"
                  onChange={handleCameraCapture}
                  className="hidden"
                />

                {/* Classify Button */}
                {selectedImage && (
                  <Button
                    onClick={classifyWaste}
                    disabled={isClassifying}
                    className="w-full bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-600 hover:to-teal-700 text-white"
                  >
                    {isClassifying ? (
                      <div className="flex items-center space-x-2">
                        <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent" />
                        <span>Classifying...</span>
                      </div>
                    ) : (
                      <div className="flex items-center space-x-2">
                        <Sparkles className="h-4 w-4" />
                        <span>Classify Waste</span>
                      </div>
                    )}
                  </Button>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Right Column - Classification Results */}
          <div className="space-y-6">
            {classification ? (
              <Card className="bg-white/80 backdrop-blur-sm border-emerald-200/50 shadow-lg">
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <Info className="h-5 w-5 text-emerald-600" />
                    <span>Classification Results</span>
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-6">
                  
                  {/* Material Type */}
                  <div className="text-center">
                    <Badge 
                      className={`${getMaterialColor(classification.material_type)} text-white px-4 py-2 text-lg font-semibold`}
                    >
                      {formatMaterialName(classification.material_type)}
                    </Badge>
                  </div>

                  {/* Confidence Score */}
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">Confidence Level</span>
                      <span className="font-semibold">{Math.round(classification.confidence * 100)}%</span>
                    </div>
                    <Progress 
                      value={classification.confidence * 100} 
                      className="h-2"
                    />
                  </div>

                  <Separator />

                  {/* Recycle Value */}
                  <div className="bg-green-50 rounded-lg p-4 border border-green-200">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                        <DollarSign className="h-5 w-5 text-green-600" />
                        <span className="font-semibold text-green-800">Recycle Value</span>
                    </div>
                    <div className="text-right">
                        <p className="text-2xl font-bold text-green-600">
                            {/* Change the currency symbol from $ to ₹ and remove toFixed(2) if you prefer integer */}
                            ₹{classification.recycle_value.toFixed(2)} 
                        </p>
                        <p className="text-sm text-green-600">per kg</p>
                    </div>
                  </div>
                  </div>

                  {/* Description */}
                  <div className="space-y-2">
                    <h4 className="font-semibold text-gray-800">Description</h4>
                    <p className="text-gray-600 text-sm leading-relaxed">
                      {classification.description}
                    </p>
                  </div>

                  {/* Recommendations */}
                  <div className="space-y-3">
                    <h4 className="font-semibold text-gray-800">Recycling Tips</h4>
                    <div className="space-y-2">
                      {classification.recommendations.map((rec, index) => (
                        <div key={index} className="flex items-start space-x-2">
                          <div className="bg-emerald-100 rounded-full p-1 mt-0.5">
                            <div className="w-2 h-2 bg-emerald-600 rounded-full" />
                          </div>
                          <p className="text-sm text-gray-600 leading-relaxed">{rec}</p>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Timestamp */}
                  <div className="text-xs text-gray-500 text-center pt-4 border-t">
                    Classified on {new Date(classification.timestamp).toLocaleString()}
                  </div>
                </CardContent>
              </Card>
            ) : (
              <Card className="bg-white/80 backdrop-blur-sm border-emerald-200/50 shadow-lg">
                <CardContent className="py-12">
                  <div className="text-center space-y-4">
                    <div className="bg-emerald-100 p-6 rounded-full w-24 h-24 mx-auto flex items-center justify-center">
                      <Recycle className="h-12 w-12 text-emerald-600" />
                    </div>
                    <div>
                      <h3 className="text-lg font-semibold text-gray-800">Ready for Classification</h3>
                      <p className="text-gray-600">Upload an image to see detailed waste analysis</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>

        {/* Features Section */}
        <div className="mt-12">
          <h2 className="text-2xl font-bold text-center text-gray-800 mb-8">
            Powered by AI Technology
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card className="bg-white/60 backdrop-blur-sm border-emerald-200/50">
              <CardContent className="p-6 text-center">
                <div className="bg-emerald-100 p-4 rounded-full w-16 h-16 mx-auto mb-4 flex items-center justify-center">
                  <Sparkles className="h-8 w-8 text-emerald-600" />
                </div>
                <h3 className="font-semibold text-gray-800 mb-2">AI-Powered Classification</h3>
                <p className="text-sm text-gray-600">Advanced machine learning identifies 20+ material types with high accuracy</p>
              </CardContent>
            </Card>
            
            <Card className="bg-white/60 backdrop-blur-sm border-emerald-200/50">
              <CardContent className="p-6 text-center">
                <div className="bg-green-100 p-4 rounded-full w-16 h-16 mx-auto mb-4 flex items-center justify-center">
                  <DollarSign className="h-8 w-8 text-green-600" />
                </div>
                <h3 className="font-semibold text-gray-800 mb-2">Real-time Market Values</h3>
                <p className="text-sm text-gray-600">Current recycling prices help you understand the economic value of waste</p>
              </CardContent>
            </Card>
            
            <Card className="bg-white/60 backdrop-blur-sm border-emerald-200/50">
              <CardContent className="p-6 text-center">
                <div className="bg-blue-100 p-4 rounded-full w-16 h-16 mx-auto mb-4 flex items-center justify-center">
                  <Recycle className="h-8 w-8 text-blue-600" />
                </div>
                <h3 className="font-semibold text-gray-800 mb-2">Smart Recommendations</h3>
                <p className="text-sm text-gray-600">Get personalized tips for proper sorting and recycling practices</p>
              </CardContent>
            </Card>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;