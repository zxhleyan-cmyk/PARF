// Read and resize an image, extract edges, and detect ORB keypoints.
#include <opencv2/features2d.hpp>
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>
#include <iostream>
#include <vector>

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "usage: orb_feature_pipeline <image>\n";
        return 2;
    }
    cv::Mat image = cv::imread(argv[1], cv::IMREAD_GRAYSCALE);
    if (image.empty()) {
        std::cerr << "failed to read image\n";
        return 1;
    }
    cv::Mat resized;
    cv::resize(image, resized, cv::Size(), 0.5, 0.5, cv::INTER_AREA);
    cv::Mat edges;
    cv::Canny(resized, edges, 80.0, 160.0);
    std::vector<cv::KeyPoint> keypoints;
    cv::Ptr<cv::ORB> orb = cv::ORB::create();
    orb->detect(edges, keypoints);
    std::cout << "OK keypoints=" << keypoints.size() << "\n";
    return 0;
}
